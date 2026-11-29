"""Scelta del client LLM da variabili d'ambiente (nessuna chiamata al modello)."""

from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest import mock

from datapizza.clients.openai_like import OpenAILikeClient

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
