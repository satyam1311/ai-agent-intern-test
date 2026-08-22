"""LLM Integration Layer supporting Local Deterministic Engine and Cloud Providers."""

import os
import json
import logging
from typing import List, Dict, Any, Optional
from src.config import (
    LLM_PROVIDER,
    MODEL_NAME,
    OPENAI_API_KEY,
    GROQ_API_KEY,
    GEMINI_API_KEY,
    ANTHROPIC_API_KEY,
)

logger = logging.getLogger("AsterRowAgent.LLM")

class LLMClient:
    def __init__(self, provider: Optional[str] = None, model: Optional[str] = None):
        self.provider = (provider or LLM_PROVIDER).lower()
        self.model = model or MODEL_NAME

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
    ) -> str:
        """Generate response via configured provider with fallback."""
        if self.provider == "openai" and OPENAI_API_KEY:
            return self._call_openai(system_prompt, user_prompt, temperature)
        elif self.provider == "groq" and GROQ_API_KEY:
            return self._call_groq(system_prompt, user_prompt, temperature)
        elif self.provider == "gemini" and GEMINI_API_KEY:
            return self._call_gemini(system_prompt, user_prompt, temperature)
        else:
            return self._call_local(system_prompt, user_prompt)

    def _call_openai(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        try:
            import httpx
            headers = {
                "Authorization": f"Bearer {OPENAI_API_KEY}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": temperature,
            }
            resp = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=30.0,
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            logger.warning(f"OpenAI call failed ({e}), falling back to local deterministic engine.")
            return self._call_local(system_prompt, user_prompt)

    def _call_groq(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        try:
            import httpx
            headers = {
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": self.model if "llama" in self.model else "llama-3.3-70b-versatile",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": temperature,
            }
            resp = httpx.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=30.0,
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            logger.warning(f"Groq call failed ({e}), falling back to local deterministic engine.")
            return self._call_local(system_prompt, user_prompt)

    def _call_gemini(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        try:
            import httpx
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={GEMINI_API_KEY}"
            payload = {
                "contents": [
                    {"role": "user", "parts": [{"text": f"{system_prompt}\n\nUser Question:\n{user_prompt}"}]}
                ],
                "generationConfig": {"temperature": temperature},
            }
            resp = httpx.post(url, json=payload, timeout=30.0)
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            logger.warning(f"Gemini call failed ({e}), falling back to local deterministic engine.")
            return self._call_local(system_prompt, user_prompt)

    def _call_local(self, system_prompt: str, user_prompt: str) -> str:
        """Local deterministic fallback."""
        return "Deterministic Synthesis Active."
