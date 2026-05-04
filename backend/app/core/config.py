import os
from pathlib import Path

from dotenv import load_dotenv

# Project root (directory that contains `app/`)
_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(_ROOT / ".env")

# Hugging Face Inference Providers (OpenAI-compatible `/v1/chat/completions`).
# HF_TOKEN must be a fine-grained token with "Make calls to Inference Providers"
# (classic read tokens are not enough). Create one at:
# https://huggingface.co/settings/tokens/new?ownUserPermissions=inference.serverless.write&tokenType=fineGrained
# Docs: https://huggingface.co/docs/api-inference/en/index
def _hf_api_base() -> str:
    raw = os.environ.get(
        "HF_API_URL",
        "https://router.huggingface.co/v1",
    ).rstrip("/")
    # api-inference.huggingface.co is retired; normalize old .env values.
    if "api-inference.huggingface.co" in raw:
        return "https://router.huggingface.co/v1"
    if raw == "https://router.huggingface.co":
        return "https://router.huggingface.co/v1"
    return raw


HF_API_BASE = _hf_api_base()

HF_TOKEN = os.environ.get("HF_TOKEN", "")

# Short names used in services -> Hugging Face model repo IDs
HF_MODELS = {
    "mistral": "mistralai/Mistral-7B-Instruct-v0.2",
    "llama3": "meta-llama/Meta-Llama-3-8B-Instruct",
    "deepseek": "deepseek-ai/deepseek-coder-6.7b-instruct",
    "deepseek-coder": "deepseek-ai/deepseek-coder-6.7b-instruct",
}

# Which HF_MODELS key each pipeline stage uses (change models in one place)
MODEL_REGISTRY = {
    "classifier": "mistral",
    "arithmetic_fallback": "mistral",
    "algebra_fallback": "deepseek",
    "word_problem": "mistral",
    "fallback": "llama3",
    "explanation": "llama3",
}


def hf_chat_completions_url() -> str:
    return f"{HF_API_BASE}/chat/completions"


def hf_headers() -> dict:
    if not HF_TOKEN:
        return {}
    return {"Authorization": f"Bearer {HF_TOKEN}"}
