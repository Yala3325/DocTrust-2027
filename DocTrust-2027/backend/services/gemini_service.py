"""Central Google Gemini API service using the official google-genai SDK."""

from __future__ import annotations

import json
import logging
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from pathlib import Path
from typing import Any, Dict, Optional, Type, TypeVar

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

logger = logging.getLogger("doctrust.gemini_service")

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

PLACEHOLDER_KEYS = {"", "your_api_key", "your-api-key", "changeme", "none", "null"}

T = TypeVar("T", bound=BaseModel)


class GeminiConfigurationError(Exception):
    """Raised when GEMINI_API_KEY is missing or invalidly configured."""


class GeminiExecutionError(Exception):
    """Raised when Gemini API invocation or structured validation fails."""


def _reload_env() -> None:
    """Load environment variables from backend/.env without overriding explicit process env."""
    if ENV_PATH.exists():
        load_dotenv(dotenv_path=ENV_PATH, override=False)


def get_gemini_api_key() -> str:
    _reload_env()
    return (os.getenv("GEMINI_API_KEY") or "").strip()


def get_gemini_model() -> str:
    _reload_env()
    model = (os.getenv("GEMINI_MODEL") or "gemini-2.5-flash").strip()
    return model or "gemini-2.5-flash"


def is_gemini_configured() -> bool:
    """Return True only when a non-placeholder GEMINI_API_KEY is present."""
    key = get_gemini_api_key()
    return bool(key) and key.lower() not in PLACEHOLDER_KEYS


def _extract_json_payload(raw_text: str) -> Dict[str, Any]:
    """Parse JSON from model text, stripping optional markdown code fences."""
    cleaned = (raw_text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        cleaned = cleaned.strip()

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            parsed = json.loads(cleaned[start : end + 1])
        else:
            raise

    if not isinstance(parsed, dict):
        raise ValueError("Expected top-level JSON object from Gemini response.")
    return parsed


class GeminiService:
    """Centralized wrapper around Google Gemini for structured agent calls."""

    def __init__(self, timeout_seconds: float = 45.0, max_retries: int = 2) -> None:
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

    def ensure_configured(self) -> str:
        if not is_gemini_configured():
            raise GeminiConfigurationError(
                "Gemini API key is not configured. Set GEMINI_API_KEY in backend/.env to enable AI verification."
            )
        return get_gemini_api_key()

    def generate_structured(
        self,
        *,
        agent_name: str,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
    ) -> T:
        """Invoke Gemini and validate the returned JSON against a Pydantic schema."""
        api_key = self.ensure_configured()
        model_name = get_gemini_model()
        client = genai.Client(api_key=api_key)

        last_error: Optional[Exception] = None

        for attempt in range(self.max_retries + 1):
            try:
                def _call_api() -> str:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=user_prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            response_mime_type="application/json",
                            temperature=0.1,
                        ),
                    )
                    return response.text or ""

                with ThreadPoolExecutor(max_workers=1) as executor:
                    future = executor.submit(_call_api)
                    raw_text = future.result(timeout=self.timeout_seconds)

                if not raw_text.strip():
                    raise ValueError("Empty response received from Gemini model.")

                parsed = _extract_json_payload(raw_text)
                validated = schema.model_validate(parsed)
                return validated

            except FuturesTimeoutError as exc:
                last_error = exc
                logger.warning(
                    "Gemini timeout in %s (attempt %d/%d)",
                    agent_name,
                    attempt + 1,
                    self.max_retries + 1,
                )
            except (ValidationError, ValueError, json.JSONDecodeError) as exc:
                last_error = exc
                logger.warning(
                    "Gemini structured validation failed in %s (attempt %d/%d): %s",
                    agent_name,
                    attempt + 1,
                    self.max_retries + 1,
                    exc,
                )
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "Gemini API error in %s (attempt %d/%d): %s",
                    agent_name,
                    attempt + 1,
                    self.max_retries + 1,
                    type(exc).__name__,
                )

            if attempt < self.max_retries:
                time.sleep(1.2 * (attempt + 1))

        raise GeminiExecutionError(
            f"{agent_name} failed after {self.max_retries + 1} attempts: {last_error}"
        )


gemini_service = GeminiService()
