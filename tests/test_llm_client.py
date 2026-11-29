"""Scelta del client LLM da variabili d'ambiente (nessuna chiamata al modello)."""

from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest import mock

from datapizza.clients.openai_like import OpenAILikeClient
from datapizza.memory import Memory
from datapizza.tools import Tool
from datapizza.type import ROLE, FunctionCallBlock, FunctionCallResultBlock, TextBlock

from breakfix import agent
from breakfix.agent import (DEEPSEEK_BASE_URL, MAX_OUTPUT_TOKENS, OLLAMA_BASE_URL, build_llm_client,
                            generation_kwargs)


def llm_env(**values: str) -> mock._patch_dict:
    """Ambiente con solo le variabili LLM indicate (senza svuotare quelle di sistema: servono a SSL)."""
    env = {key: value for key, value in os.environ.items() if not key.startswith(("LLM_", "OLLAMA_"))}
    return mock.patch.dict(os.environ, {**env, **values}, clear=True)


class OllamaClientTest(unittest.TestCase):
    def test_ollama_needs_no_api_key(self) -> None:
        with llm_env(LLM_PROVIDER="ollama"):
            client = build_llm_client()

        self.assertIsInstance(client, OpenAILikeClient)
        self.assertEqual(client.model_name, "breakfix-qwen3-8b")
        self.assertEqual(client.base_url, OLLAMA_BASE_URL)

    def test_model_and_url_can_be_overridden(self) -> None:
        with llm_env(LLM_PROVIDER="ollama", LLM_MODEL="qwen3:8b", OLLAMA_BASE_URL="http://ollama:11434/v1"):
            client = build_llm_client()

        self.assertEqual(client.model_name, "qwen3:8b")
        self.assertEqual(client.base_url, "http://ollama:11434/v1")

    def test_the_url_argument_wins_over_the_env(self) -> None:
        # Il server scelto nella pagina: vale per quel client, il .env resta com'è.
        with llm_env(LLM_PROVIDER="ollama", OLLAMA_BASE_URL="http://ollama:11434/v1"):
            client = build_llm_client("ollama", "qwen3.8-flash-next", "http://10.0.0.5:8002/v1")
            self.assertEqual(build_llm_client().base_url, "http://ollama:11434/v1")

        self.assertEqual(client.base_url, "http://10.0.0.5:8002/v1")


class DeepSeekClientTest(unittest.TestCase):
    def test_deepseek_uses_its_openai_compatible_api(self) -> None:
        with llm_env(LLM_PROVIDER="deepseek", DEEPSEEK_API_KEY="sk-prova"):
            client = build_llm_client()

        self.assertIsInstance(client, OpenAILikeClient)
        self.assertEqual(client.model_name, "deepseek-flash")
        self.assertEqual(client.base_url, DEEPSEEK_BASE_URL)
        self.assertEqual(client.api_key, "sk-prova")

    def test_deepseek_needs_its_key(self) -> None:
        with llm_env(DEEPSEEK_API_KEY=""), self.assertRaises(SystemExit) as raised:
            build_llm_client("deepseek", "deepseek-v4-pro")
        self.assertIn("DEEPSEEK_API_KEY", str(raised.exception.code))

    def test_deepseek_never_thinks_and_ignores_the_env_effort(self) -> None:
        # Con i tool DeepSeek vuole indietro il reasoning_content, che la memory non conserva: si spegne.
        # LLM_REASONING_EFFORT del .env è pensato per qwen su Ollama ("none"), DeepSeek non lo accetta.
        with llm_env(LLM_REASONING_EFFORT="none", DEEPSEEK_API_KEY="sk-prova"):
            kwargs = generation_kwargs(build_llm_client("deepseek", "deepseek-v4-pro"))
        self.assertEqual(kwargs, {"max_tokens": MAX_OUTPUT_TOKENS,
                                  "extra_body": {"thinking": {"type": "disabled"}}})

    def test_deepseek_thinks_only_without_tools_and_when_asked(self) -> None:
        thinking_off = {"thinking": {"type": "disabled"}}
        with llm_env(DEEPSEEK_API_KEY="sk-prova", DEEPSEEK_THINKING="high"):
            client = build_llm_client("deepseek", "deepseek-v4-pro")
            # Giudice, tutor, Oracolo: nessun tool, il reasoning_content non va rimandato.
            self.assertEqual(generation_kwargs(client, tools=False),
                             {"max_tokens": MAX_OUTPUT_TOKENS, "reasoning_effort": "high",
                              "extra_body": {"thinking": {"type": "enabled"}}})
            # Fixer e author (il default): spento anche se richiesto, altrimenti 400 al secondo passo.
            self.assertEqual(generation_kwargs(client)["extra_body"], thinking_off)
        for value in ("", "disabled"):
            with self.subTest(value), llm_env(DEEPSEEK_API_KEY="sk-prova", DEEPSEEK_THINKING=value):
                kwargs = generation_kwargs(build_llm_client("deepseek", "deepseek-v4-pro"), tools=False)
                self.assertEqual(kwargs["extra_body"], thinking_off)
                self.assertNotIn("reasoning_effort", kwargs)

    def test_other_clients_ignore_deepseek_thinking(self) -> None:
        with llm_env(DEEPSEEK_THINKING="high"):
            self.assertEqual(generation_kwargs(build_llm_client("ollama", "m"), tools=False),
                             {"max_tokens": MAX_OUTPUT_TOKENS})


class ParallelToolCallsTest(unittest.TestCase):
    """Due comandi chiesti insieme: un solo messaggio assistant con tutte e due le chiamate, poi i risultati."""

    def _memory(self) -> Memory:
        tool = Tool(func=lambda command: "", name="exec_in_sandbox", description="esegue un comando")
        memory = Memory()
        memory.add_turn(TextBlock(content="Il gestionale non parte"), role=ROLE.USER)
        # Come AgentRunner: il testo e le chiamate in due turni, poi un turno per ogni risultato.
        memory.add_turn(TextBlock(content="Guardo i permessi."), role=ROLE.ASSISTANT)
        memory.add_turn([FunctionCallBlock(id="c1", arguments={"command": "id app"}, name=tool.name, tool=tool),
                         FunctionCallBlock(id="c2", arguments={"command": "ls -l /srv"}, name=tool.name, tool=tool)],
                        role=ROLE.ASSISTANT)
        memory.add_turn(FunctionCallResultBlock(id="c1", tool=tool, result="uid=1000(app)"), role=ROLE.TOOL)
        memory.add_turn(FunctionCallResultBlock(id="c2", tool=tool, result="drwx------ app"), role=ROLE.TOOL)
        return memory

    def test_parallel_calls_are_one_assistant_message(self) -> None:
        with llm_env(DEEPSEEK_API_KEY="sk-prova"):
            for client in (build_llm_client("deepseek", "deepseek-v4-pro"), build_llm_client("ollama", "m")):
                with self.subTest(client.model_name):
                    messages = client._memory_to_contents("sistema", None, self._memory())
                    self.assertEqual([m["role"] for m in messages], ["system", "user", "assistant", "tool", "tool"])
                    self.assertEqual(messages[2]["content"], "Guardo i permessi.")
                    self.assertEqual([c["id"] for c in messages[2]["tool_calls"]], ["c1", "c2"])
                    self.assertEqual([m["tool_call_id"] for m in messages[3:]], ["c1", "c2"])

    def test_a_single_call_without_text_is_unchanged(self) -> None:
        tool = Tool(func=lambda command: "", name="exec_in_sandbox", description="esegue un comando")
        memory = Memory()
        memory.add_turn([FunctionCallBlock(id="c1", arguments={"command": "id"}, name=tool.name, tool=tool)],
                        role=ROLE.ASSISTANT)
        memory.add_turn(FunctionCallResultBlock(id="c1", tool=tool, result="uid=0"), role=ROLE.TOOL)
        messages = build_llm_client("ollama", "m")._memory_to_contents(None, None, memory)
        self.assertEqual([(m["role"], m.get("tool_call_id")) for m in messages], [("assistant", None), ("tool", "c1")])
        self.assertEqual(len(messages[0]["tool_calls"]), 1)


class GenerationKwargsTest(unittest.TestCase):
    def test_reasoning_effort_only_when_set(self) -> None:
        with llm_env():
            self.assertEqual(generation_kwargs(), {"max_tokens": MAX_OUTPUT_TOKENS})
        with llm_env(LLM_REASONING_EFFORT="none"):
            self.assertEqual(generation_kwargs()["reasoning_effort"], "none")

    def test_reasoning_effort_only_for_ollama_and_vllm(self) -> None:
        # Il .env pensato per qwen su Ollama vale anche quando nella pagina si sceglie OpenAI: la sua
        # Responses API rifiuta reasoning_effort (TypeError), quindi a lui non va passato.
        with llm_env(LLM_REASONING_EFFORT="none", OPENAI_API_KEY="sk-prova"):
            self.assertEqual(generation_kwargs(build_llm_client("ollama", "qwen3:8b"))["reasoning_effort"], "none")
            self.assertEqual(generation_kwargs(build_llm_client("openai", "gpt-5.6-luna")),
                             {"max_tokens": MAX_OUTPUT_TOKENS})


    def test_the_client_can_carry_its_own_effort(self) -> None:
        # Quello scelto nella pagina vince sul .env; "" vuol dire non inviarlo.
        with llm_env(LLM_REASONING_EFFORT="none"):
            self.assertEqual(generation_kwargs(build_llm_client("ollama", "m", None, "xhigh"))["reasoning_effort"],
                             "xhigh")
            self.assertNotIn("reasoning_effort", generation_kwargs(build_llm_client("ollama", "m", None, "")))
            self.assertEqual(generation_kwargs(build_llm_client("ollama", "m"))["reasoning_effort"], "none")


class SettingsTest(unittest.TestCase):
    def test_settings_set_after_import_are_used(self) -> None:
        # Il .env viene caricato in main(), dopo gli import: le impostazioni vanno lette quando servono.
        with mock.patch.dict(os.environ, {"BREAKFIX_MAX_STEPS": "7", "BREAKFIX_AUDIT_DIR": "altrove/audit",
                                          "BREAKFIX_MEMORY": "altrove/memory.json"}):
            self.assertEqual(agent.max_steps(), 7)
            self.assertEqual(agent.default_audit_dir(), Path("altrove/audit"))
            self.assertEqual(agent.memory_path(), Path("altrove/memory.json"))


if __name__ == "__main__":
    unittest.main()
