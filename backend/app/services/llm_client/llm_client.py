import requests

from app.core.config import HF_MODELS, hf_headers, hf_chat_completions_url

_INFERENCE_PERM_HINT = (
    " Use a fine-grained Hugging Face token with permission "
    "'Make calls to Inference Providers': "
    "https://huggingface.co/settings/tokens/new?ownUserPermissions=inference.serverless.write&tokenType=fineGrained"
)


def _permission_error_hint(detail) -> str:
    text = str(detail)
    if "sufficient permissions" in text and "Inference Providers" in text:
        return _INFERENCE_PERM_HINT
    return ""


def _extract_generated_text(result, prompt: str) -> str:
    text = None

    if isinstance(result, dict):
        if "error" in result:
            err = result["error"]
            return f"Hugging Face API error: {err}"
        if "generated_text" in result:
            text = result["generated_text"]
        elif isinstance(result.get("choices"), list) and result["choices"]:
            msg = result["choices"][0].get("message") or {}
            text = msg.get("content", "")
        else:
            return str(result)
    elif isinstance(result, list) and result:
        first = result[0]
        if isinstance(first, dict) and "error" in first:
            return f"Hugging Face API error: {first['error']}"
        if isinstance(first, dict) and "generated_text" in first:
            text = first["generated_text"]
        else:
            return str(result)
    else:
        return str(result)

    if not isinstance(text, str):
        return str(text)
    if text.startswith(prompt):
        return text[len(prompt) :].strip()
    if prompt and prompt in text:
        return text.replace(prompt, "", 1).strip()
    return text.strip()


def call_llm(model_key: str, prompt: str) -> str:
    if not hf_headers():
        return (
            "HF_TOKEN is not set. Use a fine-grained token with "
            "'Make calls to Inference Providers' — see app/core/config.py comments."
        )

    model_id = HF_MODELS.get(model_key)
    if not model_id:
        return f"Unknown model key: {model_key!r}. Valid keys: {list(HF_MODELS)}"

    url = hf_chat_completions_url()
    try:
        response = requests.post(
            url,
            headers=hf_headers(),
            json={
                "model": model_id,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 512,
                "temperature": 0.2,
            },
            timeout=120,
        )
        response.raise_for_status()
        result = response.json()
    except requests.HTTPError as e:
        try:
            detail = e.response.json() if e.response is not None else str(e)
        except Exception:
            detail = e.response.text if e.response is not None else str(e)
        code = e.response.status_code if e.response is not None else "?"
        hint = _permission_error_hint(detail)
        return f"Hugging Face HTTP {code}: {detail}{hint}"
    except requests.RequestException as e:
        return f"Hugging Face request failed: {e}"

    # Some endpoints ignore return_full_text; still try to strip the prompt.
    text = _extract_generated_text(result, prompt)
    if text.startswith("Hugging Face API error:"):
        hint = _permission_error_hint(text)
        return text + hint if hint else text
    return text
