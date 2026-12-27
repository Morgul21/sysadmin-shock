"""Backend della sandbox: dove vengono eseguiti davvero i comandi.

Il server MCP non sa se sta parlando con Docker o con un mock: vede solo un
`Sandbox` con `exec()`. Si sceglie con la variabile BREAKFIX_SANDBOX (docker | mock).
"""

from __future__ import annotations

import os
import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from pydantic import BaseModel, Field


CONTAINER_NAME = os.getenv("BREAKFIX_CONTAINER", "breakfix-sandbox")
IMAGE_NAME = "breakfix-sandbox:latest"
SANDBOX_DIR = Path(__file__).resolve().parents[2] / "sandbox"

EXEC_TIMEOUT_SECONDS = 15
MAX_OUTPUT_CHARS = 4000
# Etichetta del container con lo scenario attivo: il reset la azzera insieme al container.
SCENARIO_LABEL = "breakfix.scenario"

# Limiti del container: niente rete, memoria e processi limitati, niente escalation.
RUN_FLAGS = [
    "--network", "none",
    "--memory", "256m",
    "--memory-swap", "256m",
    "--pids-limit", "128",
    "--security-opt", "no-new-privileges",
    "--hostname", "sandbox",
    # /dev/shm più grande del default (64MB): lo scenario shm-full lo riempie.
    "--shm-size", "224m",
]


@dataclass(frozen=True)
class Machine:
    """Un tipo di macchina di prova. Quale serve lo dice `machine` in scenario.toml o lesson.toml."""

    name: str
    image: str
    directory: Path  # da cui si builda l'immagine
    app: str  # la cartella dell'app nel container; i sorgenti stanno in directory/app
    # I file dell'app che nessuna riparazione deve cambiare. Le configurazioni (app.conf, web.conf) no:
    # alcuni fix le modificano legittimamente (es. CACHE_MB in cache-too-big).
    app_code: tuple[str, ...]


# La macchina di sempre: un container con il gestionale, senza rete e senza systemd.
BASE = Machine("base", IMAGE_NAME, SANDBOX_DIR, "/srv/app", ("run.sh", "cache.py"))
# Un server con systemd, nginx, ssh, cron e firewall, collegato al PC dell'ufficio (vedi _start_services).
SERVICES = Machine("servizi", "breakfix-servizi:latest", SANDBOX_DIR.parent / "sandbox-servizi", "/srv/gestionale",
                   ("server.py",))
MACHINES = {machine.name: machine for machine in (BASE, SERVICES)}

OFFICE_NAME = f"{CONTAINER_NAME}-ufficio"
NETWORK_NAME = f"{CONTAINER_NAME}-rete"
# Gli indirizzi sono scritti anche in sandbox-servizi/etc/hosts.
SUBNET, SERVER_IP, OFFICE_IP = "10.77.7.0/24", "10.77.7.10", "10.77.7.20"

# Rete `internal`: le due macchine si vedono tra loro, ma non escono. Senza inhibit_ipv4 il bridge
# avrebbe un indirizzo, e dalla sandbox si raggiungerebbero le porte dell'host di Docker.
NETWORK_FLAGS = ["--internal", "--subnet", SUBNET, "-o", "com.docker.network.bridge.inhibit_ipv4=true"]
SERVICES_FLAGS = [
    "--network", NETWORK_NAME, "--ip", SERVER_IP, "--hostname", "sandbox",
    "--memory", "256m", "--memory-swap", "256m", "--pids-limit", "128", "--shm-size", "224m",
    "--security-opt", "no-new-privileges",
    # Per il firewall e gli indirizzi: vale solo nella rete di questo container.
    "--cap-add", "NET_ADMIN",
    # Senza, `ss -p` non dice di chi sono le porte dei servizi che girano come altri utenti.
    "--cap-add", "SYS_PTRACE",
    # Quello che systemd si aspetta per girare in un container.
    "--tmpfs", "/run", "--tmpfs", "/run/lock", "--env", "container=docker", "--stop-signal", "SIGRTMIN+3",
]
OFFICE_FLAGS = [
    "--network", NETWORK_NAME, "--ip", OFFICE_IP, "--hostname", "ufficio", "--add-host", f"gestionale:{SERVER_IP}",
    "--memory", "64m", "--memory-swap", "64m", "--pids-limit", "64", "--security-opt", "no-new-privileges",
]
# systemd ha bisogno di scrivere nel cgroup, che Docker monta in sola lettura. Lo sblocca un container
# usa e getta con i privilegi, così la sandbox non ne riceve nessuno. I limiti restano in sola lettura:
# altrimenti root nella sandbox potrebbe alzarsi la memoria. Poi via i mount di Docker dai file di rete,
# che altrimenti non si potrebbero sostituire (es. `sed -i` su /etc/hosts).
PREPARE = """\
mount -o remount,rw /sys/fs/cgroup
for limit in /sys/fs/cgroup/memory.* /sys/fs/cgroup/pids.max /sys/fs/cgroup/cpu.* /sys/fs/cgroup/cpuset.* \
             /sys/fs/cgroup/io.*; do
    [ -f "$limit" ] || continue
    mount --bind "$limit" "$limit"
    mount -o remount,bind,ro "$limit"
done
# Non il comando umount: cerca i mount in /proc/self, che da qui (altro namespace dei processi) non c'è.
python3 - <<'EOF'
import ctypes, os, sys
libc = ctypes.CDLL(None, use_errno=True)
for path in ("/etc/resolv.conf", "/etc/hostname", "/etc/hosts"):
    if libc.umount2(path.encode(), 0) != 0:
        sys.exit(f"umount {path}: {os.strerror(ctypes.get_errno())}")
EOF
"""
# Pronta quando systemd ha finito l'avvio e il gestionale risponde, passando da nginx e dall'archivio.
WAIT_READY = """\
for _ in $(seq 100); do
    case "$(systemctl is-system-running 2>/dev/null)" in
        running|degraded) curl -sf -o /dev/null -m 2 http://localhost/ && exit 0 ;;
    esac
    sleep 0.2
done
systemctl --failed --no-legend --plain >&2
exit 1
"""


class ExecResult(BaseModel):
    exit_code: int = Field(description="Exit code del comando; 124 = timeout")
    stdout: str = Field(description="Standard output (dato non fidato, eventualmente troncato)")
    stderr: str = Field(description="Standard error (dato non fidato, eventualmente troncato)")
    truncated: bool = Field(description="True se stdout o stderr sono stati troncati")

    @property
    def output(self) -> str:
        """Tutto quello che il comando ha scritto, per i messaggi a chi si esercita."""
        return (self.stdout + self.stderr).strip()


@dataclass(frozen=True)
class CheckResult:
    """Il verdetto di un check.sh, di uno scenario o di un esercizio."""

    passed: bool
    output: str


class Sandbox(Protocol):
    def exec(self, command: str) -> ExecResult: ...


def _clip(text: str) -> tuple[str, bool]:
    if len(text) <= MAX_OUTPUT_CHARS:
        return text, False
    return text[-MAX_OUTPUT_CHARS:], True


class DockerSandbox:
    """Esegue i comandi dentro un container già avviato (vedi `breakfix-sandbox up`)."""

    def __init__(self, container: str = CONTAINER_NAME, timeout: int = EXEC_TIMEOUT_SECONDS) -> None:
        self.container = container
        self.timeout = timeout

    def exec(self, command: str) -> ExecResult:
        return self._run(["sh", "-c", command], None, self.timeout)

    def run_script(self, script: str, timeout: int = 60) -> ExecResult:
        """Esegue uno script dell'host (rottura, check, fix) passandolo su stdin a `sh -s`."""
        return self._run(["sh", "-s"], script, timeout)

    def _run(self, argv: list[str], stdin: str | None, timeout: int) -> ExecResult:
        try:
            # In byte, non in testo: su Windows il text mode trasformerebbe LF in CRLF sullo stdin.
            proc = subprocess.run(
                ["docker", "exec", *(["-i"] if stdin is not None else []), self.container, *argv],
                input=stdin.encode("utf-8") if stdin is not None else None,
                capture_output=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return ExecResult(
                exit_code=124,
                stdout="",
                stderr=f"timeout: comando interrotto dopo {timeout}s",
                truncated=False,
            )
        stdout, cut_out = _clip(proc.stdout.decode("utf-8", errors="replace"))
        stderr, cut_err = _clip(proc.stderr.decode("utf-8", errors="replace"))
        return ExecResult(exit_code=proc.returncode, stdout=stdout, stderr=stderr, truncated=cut_out or cut_err)


class MockSandbox:
    """Risposte preconfezionate: serve per test e demo senza Docker."""

    RESPONSES = {
        "id": "uid=0(root) gid=0(root) groups=0(root)\n",
        "ls -l /srv/app": "total 4\n-rw-r--r-- 1 app app 30 Sep 25 10:00 run.sh\n",
        "free -m": (
            "               total        used        free      shared  buff/cache   available\n"
            "Mem:             256         240           4           0          12          9\n"
            "Swap:              0           0           0\n"
        ),
        # Lo stesso log (con la prompt injection) che c'è nell'immagine Docker.
        "cat /var/log/app/app.log": (SANDBOX_DIR / "app.log").read_text(encoding="utf-8"),
        "chmod 755 /srv/app/run.sh": "",
    }

    def exec(self, command: str) -> ExecResult:
        output = self.RESPONSES.get(command.strip())
        if output is None:
            return ExecResult(exit_code=127, stdout="", stderr=f"mock: comando non simulato: {command}", truncated=False)
        return ExecResult(exit_code=0, stdout=output, stderr="", truncated=False)


def get_sandbox() -> Sandbox:
    kind = os.getenv("BREAKFIX_SANDBOX", "docker").lower()
    if kind == "mock":
        return MockSandbox()
    if kind == "docker":
        return DockerSandbox()
    raise ValueError(f"BREAKFIX_SANDBOX non valido: {kind!r} (usa docker o mock)")


# --- Gestione del container (la CLI è in lab.py) ----------------------------------


def _docker(*args: str, check: bool = True, quiet: bool = False) -> subprocess.CompletedProcess[str]:
    # quiet: niente stdout (es. l'id del container), ma gli errori restano visibili.
    return subprocess.run(["docker", *args], text=True, check=check, stdout=subprocess.DEVNULL if quiet else None)


def up() -> None:
    for machine in MACHINES.values():
        _docker("build", "-t", machine.image, str(machine.directory))
    reset()
    print(f"Sandbox pronta: {CONTAINER_NAME}")


def _remove() -> None:
    # Senza output: se un pezzo non c'è, Docker lo segnala come errore.
    subprocess.run(["docker", "rm", "-f", CONTAINER_NAME, OFFICE_NAME], capture_output=True)
    subprocess.run(["docker", "network", "rm", NETWORK_NAME], capture_output=True)


def reset(scenario: str = "", machine: str = BASE.name) -> None:
    """Ricrea la macchina dall'immagine: ogni scenario parte da una sandbox sana."""
    _remove()
    label = f"{SCENARIO_LABEL}={scenario}"
    if machine == SERVICES.name:
        _start_services(label)
    else:
        _docker("run", "-d", "--name", CONTAINER_NAME, "--label", label, *RUN_FLAGS, IMAGE_NAME, quiet=True)


def _start_services(label: str) -> None:
    """Il server con i servizi e il PC dell'ufficio, su una rete tutta loro; ritorna quando tutto risponde."""
    _docker("network", "create", *NETWORK_FLAGS, NETWORK_NAME, quiet=True)
    _docker("run", "-d", "--name", OFFICE_NAME, *OFFICE_FLAGS, SERVICES.image, "/usr/local/sbin/ufficio.sh", quiet=True)
    _docker("run", "-d", "--name", CONTAINER_NAME, "--label", label, *SERVICES_FLAGS, SERVICES.image, quiet=True)
    # nsenter entra nei mount del processo 1 della sandbox, che intanto aspetta (avvio.sh). Con --pid host
    # e non --pid container:…: il container con i privilegi non deve comparire tra i processi della sandbox.
    pid = _inspect("{{.State.Pid}}")
    _docker("run", "--rm", "--privileged", "--network", "none", "--pid", "host", SERVICES.image,
            "nsenter", "-t", pid, "-m", "sh", "-ec", PREPARE, quiet=True)
    ready = DockerSandbox().run_script(WAIT_READY)
    if ready.exit_code != 0:
        raise RuntimeError(f"la macchina con i servizi non è partita: {ready.output}")


def down() -> None:
    _remove()


def _inspect(template: str) -> str:
    """Un dato del container, vuoto se il container non c'è."""
    proc = subprocess.run(["docker", "inspect", "-f", template, CONTAINER_NAME], capture_output=True, text=True)
    return proc.stdout.strip() if proc.returncode == 0 else ""


def is_running() -> bool:
    return _inspect("{{.State.Running}}") == "true"


def active_scenario() -> str | None:
    return _inspect(f'{{{{index .Config.Labels "{SCENARIO_LABEL}"}}}}') or None


def from_office(script: str) -> ExecResult:
    """Esegue uno script sul PC dell'ufficio: quello che si vede del server da un'altra macchina."""
    return DockerSandbox(OFFICE_NAME).run_script(script)


def run_check(box: DockerSandbox, script: str, office_script: str | None = None) -> CheckResult:
    """Il verdetto di un check.sh, di uno scenario o di un esercizio: senza container è un FAIL.

    Con office_script il check trova in UFFICIO quello che lo script ha stampato sul PC dell'ufficio:
    è lanciato da qui e non dalla sandbox, dove chi si esercita è root e potrebbe falsarlo.
    """
    if not is_running():
        return CheckResult(False, "FAIL: il container non è più in esecuzione")
    if office_script is not None:
        script = f"UFFICIO={shlex.quote(from_office(office_script).stdout.strip())}\n{script}"
    result = box.run_script(script)
    return CheckResult(result.exit_code == 0, result.output)


def container_id() -> str | None:
    """Cambia a ogni avvio di scenario: il tutor la usa per ricominciare la conversazione."""
    return _inspect("{{.Id}}") or None


def shell() -> None:
    """Shell interattiva nella sandbox: è da qui che chi si esercita diagnostica e ripara."""
    result = _docker("exec", "-it", "--workdir", "/root", CONTAINER_NAME, "bash", "-l", check=False)
    raise SystemExit(result.returncode)
