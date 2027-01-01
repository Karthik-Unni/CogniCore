import json
import logging
import os
from typing import Any, Dict, Optional

import requests

logger = logging.getLogger("cognicore.llm")


class LLMClient:
    """
    Unified LLM Client wrapper supporting OpenAI, Gemini, Claude, Ollama, and a Mock fallback.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.degraded = False
        self.timeout = float(self.config.get("timeout", 30))
        self.provider = self.config.get("provider", "mock").lower()
        self.model = self.config.get("model", "")
        self.api_key = self.config.get("api_key") or os.environ.get("COGNICORE_API_KEY")
        self.api_url = self.config.get("api_url")

        # Set default models based on provider if not provided
        if not self.model:
            if self.provider == "openai":
                self.model = "gpt-4o-mini"
            elif self.provider == "gemini":
                self.model = "gemini-2.5-flash"
            elif self.provider == "claude":
                self.model = "claude-3-5-sonnet-20240620"
            elif self.provider == "ollama":
                self.model = "llama3"
            elif self.provider == "loomgpt":
                self.model = "loomgpt-local"
            else:
                self.model = "mock-model"

        # Initialize provider-specific libraries if needed
        self._init_provider()

    def _init_provider(self):
        if self.provider == "openai":
            import openai

            self.client = openai.OpenAI(
                api_key=self.api_key, base_url=self.api_url, timeout=self.timeout
            )
        elif self.provider == "gemini":
            from google import genai

            self.client = genai.Client(
                api_key=self.api_key, http_options={"timeout": int(self.timeout * 1000)}
            )
        elif self.provider == "claude":
            import anthropic

            self.client = anthropic.Anthropic(
                api_key=self.api_key, base_url=self.api_url, timeout=self.timeout
            )
        elif self.provider == "ollama":
            self.client = self.api_url or "http://localhost:11434"
        elif self.provider == "loomgpt":
            import openai

            self.client_url = self.api_url or "http://localhost:8080/v1"
            self.client_obj = openai.OpenAI(
                api_key=self.api_key or "loomgpt-private-key",
                base_url=self.client_url,
                timeout=self.timeout,
            )
            logger.info("CogniCore running with LoomGPT private local model.")
        elif self.provider == "mock":
            self.client = None
            logger.info("CogniCore running in Mock LLM mode (no API key required).")
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

    def generate(
        self, prompt: str, system_instruction: Optional[str] = None, json_mode: bool = False
    ) -> str:
        """
        Generate completion text from prompt and system instructions.
        """
        self.degraded = False
        try:
            if self.provider == "mock":
                return self._generate_mock(prompt, system_instruction, json_mode)
            elif self.provider == "openai":
                return self._generate_openai(prompt, system_instruction, json_mode)
            elif self.provider == "gemini":
                return self._generate_gemini(prompt, system_instruction, json_mode)
            elif self.provider == "claude":
                return self._generate_claude(prompt, system_instruction, json_mode)
            elif self.provider == "ollama":
                return self._generate_ollama(prompt, system_instruction, json_mode)
            elif self.provider == "loomgpt":
                return self._generate_loomgpt(prompt, system_instruction, json_mode)
        except Exception:
            self.degraded = True
            logger.warning("Provider request failed; using offline fallback")
            return self._generate_mock(prompt, system_instruction, json_mode)

    def _generate_openai(
        self, prompt: str, system_instruction: Optional[str] = None, json_mode: bool = False
    ) -> str:
        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        response_format = {"type": "json_object"} if json_mode else None

        response = self.client.chat.completions.create(
            model=self.model, messages=messages, response_format=response_format, temperature=0.7
        )
        return response.choices[0].message.content

    def _generate_loomgpt(
        self, prompt: str, system_instruction: Optional[str] = None, json_mode: bool = False
    ) -> str:
        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        response_format = {"type": "json_object"} if json_mode else None

        response = self.client_obj.chat.completions.create(
            model=self.model or "loomgpt-local",
            messages=messages,
            response_format=response_format,
            temperature=0.7,
        )
        return response.choices[0].message.content

    def _generate_gemini(
        self, prompt: str, system_instruction: Optional[str] = None, json_mode: bool = False
    ) -> str:
        config = {"system_instruction": system_instruction}
        if json_mode:
            config["response_mime_type"] = "application/json"
        return self.client.models.generate_content(
            model=self.model, contents=prompt, config=config
        ).text

    def _generate_claude(
        self, prompt: str, system_instruction: Optional[str] = None, json_mode: bool = False
    ) -> str:
        # Claude expects system parameter separately
        kwargs = {
            "model": self.model,
            "max_tokens": 4096,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7,
        }
        if system_instruction:
            kwargs["system"] = system_instruction

        response = self.client.messages.create(**kwargs)
        return response.content[0].text

    def _generate_ollama(
        self, prompt: str, system_instruction: Optional[str] = None, json_mode: bool = False
    ) -> str:
        url = f"{self.client}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.7},
        }
        if system_instruction:
            payload["system"] = system_instruction
        if json_mode:
            payload["format"] = "json"

        response = requests.post(url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        return response.json().get("response", "")

    def _generate_mock(
        self, prompt: str, system_instruction: Optional[str] = None, json_mode: bool = False
    ) -> str:
        """
        Local deterministic text generator that matches the simulation's structure and expected formats.
        """
        if json_mode:
            return json.dumps(
                {
                    "reasoning": "No configured action selected.",
                    "plan": [],
                    "action": {"type": "IDLE", "target": "", "metadata": {}},
                }
            )
        return "No additional information is available."
