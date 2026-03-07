"""Provider pricing loader — load provider/model rates from YAML registry."""

import os
from pathlib import Path

import yaml

# Model alias -> canonical model id for lookup (handles variations like gpt-4o vs gpt-4o-2024-08-06)
MODEL_ALIASES = {
    # OpenAI
    "gpt-4o": "gpt-4o",
    "gpt-4o-mini": "gpt-4o-mini",
    "gpt-4": "gpt-4",
    "gpt-4-turbo": "gpt-4-turbo",
    "gpt-3.5-turbo": "gpt-3.5-turbo",
    # Anthropic
    "claude-sonnet-4": "claude-sonnet-4-20250514",
    "claude-3-5-sonnet": "claude-3-5-sonnet-20241022",
    "claude-3-5-haiku": "claude-3-5-haiku-20241022",
    "claude-3-opus": "claude-3-opus-20240229",
    "claude-3-sonnet": "claude-3-sonnet-20240229",
    "claude-3-haiku": "claude-3-haiku-20240307",
    # Google Gemini
    "gemini-2.5-pro": "gemini-2.5-pro",
    "gemini-2.5-flash": "gemini-2.5-flash",
    "gemini-1.5-pro": "gemini-1.5-pro",
    "gemini-1.5-flash": "gemini-1.5-flash",
    # Mistral
    "mistral-large": "mistral-large-3",
    "mistral-small": "mistral-small-3.1",
    "mistral-medium": "mistral-medium-3",
    # xAI
    "grok-4": "grok-4",
    "grok-3": "grok-3",
    "grok-4-fast": "grok-4.1-fast",
    # DeepSeek
    "deepseek-chat": "deepseek-chat",
    "deepseek-coder": "deepseek-coder",
    "deepseek-reasoner": "deepseek-reasoner",
    # Perplexity
    "sonar": "sonar",
    "sonar-pro": "sonar-pro",
}


def _config_path() -> Path:
    """Resolve provider_pricing config directory."""
    base = os.getenv("CONFIG_PATH")
    if not base:
        _root = Path(__file__).resolve().parent.parent.parent.parent.parent
        for candidate in ["./config", _root / "config"]:
            if Path(candidate).exists():
                base = str(candidate)
                break
        base = base or "./config"
    return Path(base) / "provider_pricing"


def load_provider_pricing(config_path: str | None = None) -> dict[str, dict]:
    """Load all provider pricing YAML files. Returns {provider: {models: {...}}}."""
    path = Path(config_path) if config_path else _config_path()
    if not path.exists():
        return {}

    result: dict[str, dict] = {}
    for f in path.glob("*.yaml"):
        if f.name.startswith("."):
            continue
        try:
            with open(f) as fp:
                data = yaml.safe_load(fp)
            if data and isinstance(data, dict) and data.get("provider"):
                provider = data["provider"]
                result[provider] = data
        except Exception:
            continue
    return result


def get_rate(
    provider: str,
    model: str,
    config_path: str | None = None,
) -> tuple[float, float] | None:
    """Get input and output rate (per 1M tokens) for provider+model. Returns (input, output) or None."""
    pricing = load_provider_pricing(config_path)
    provider_data = pricing.get(provider)
    if not provider_data or "models" not in provider_data:
        return None

    models = provider_data["models"]
    # Try exact match first
    if model in models:
        m = models[model]
        return (float(m.get("input_per_million", 0)), float(m.get("output_per_million", 0)))
    # Try alias
    canonical = MODEL_ALIASES.get(model) or model
    if canonical in models:
        m = models[canonical]
        return (float(m.get("input_per_million", 0)), float(m.get("output_per_million", 0)))
    # Try prefix match (gpt-4o-2024-08-06 -> gpt-4o)
    for key in models:
        if model.startswith(key) or key in model:
            m = models[key]
            return (float(m.get("input_per_million", 0)), float(m.get("output_per_million", 0)))
    return None
