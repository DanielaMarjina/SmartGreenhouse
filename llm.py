import json
import os
from urllib.error import URLError
from urllib.request import urlopen

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()


def get_llm_provider():
    provider = os.getenv("LLM_PROVIDER", "gemini").lower()

    if provider not in ("gemini", "ollama"):
        raise ValueError("Unsupported LLM provider.")

    return provider


def get_ollama_models():
    base_url = os.getenv(
        "OLLAMA_BASE_URL",
        "http://localhost:11434/v1"
    ).rstrip("/")

    if base_url.endswith("/v1"):
        base_url = base_url[:-3]

    try:
        with urlopen(f"{base_url}/api/tags", timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))

    except URLError as error:
        raise ConnectionError(
            "Could not connect to the Ollama server."
        ) from error

    return [
        model["name"]
        for model in data.get("models", [])
    ]


def get_llm_model():
    provider = get_llm_provider()

    if provider == "gemini":
        model = os.getenv("GEMINI_MODEL", "gemini-helium")

        return model

    configured_model = os.getenv("OLLAMA_MODEL")

    if configured_model:
        return configured_model

    models = get_ollama_models()

    if not models:
        raise ValueError("No Ollama models are installed.")

    preferred_model = "qwen3:1.7b"

    if preferred_model in models:
        return preferred_model

    return models[0]


def get_llm_client():
    provider = get_llm_provider()

    if provider == "gemini":
        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")

        return OpenAI(
            api_key=api_key,
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
        )

    return OpenAI(
        api_key="ollama",
        base_url=os.getenv(
            "OLLAMA_BASE_URL",
            "http://localhost:11434/v1"
        )
    )
