"""
LLM Pricing Module - Embedded pricing table for cost estimation.
Zero external dependencies. Prices in USD per 1 MILLION tokens.
Update this table when provider pricing changes.
"""

from typing import Dict, Optional, Tuple
from dataclasses import dataclass


@dataclass
class ModelPricing:
    """Pricing for a specific model (per 1M tokens)."""
    input_price: float   # USD per 1M input tokens
    output_price: float  # USD per 1M output tokens
    provider: str
    model_id: str
    is_free: bool = False


# ──────────────────────────────────────────────────────────────────────────────
# MASTER PRICING TABLE
# Format: "model_identifier": ModelPricing(input_per_1M, output_per_1M, provider, model_id)
# Prices sourced from public provider pricing pages (2025-01).
# ──────────────────────────────────────────────────────────────────────────────

PRICING_TABLE: Dict[str, ModelPricing] = {
    # ─── OpenAI / Azure OpenAI ───
    "gpt-5.5":           ModelPricing(5.00,   30.00,  "openai", "gpt-5.5"),
    "gpt-5.4":           ModelPricing(2.50,   15.00,  "openai", "gpt-5.4"),
    "gpt-5.3":           ModelPricing(1.25,    7.50,  "openai", "gpt-5.3"),
    "gpt-5.2":           ModelPricing(0.60,    3.60,  "openai", "gpt-5.2"),
    "gpt-5.1":           ModelPricing(0.30,    1.80,  "openai", "gpt-5.1"),
    "gpt-5":             ModelPricing(1.25,    7.50,  "openai", "gpt-5"),
    "gpt-4.1":           ModelPricing(2.00,    8.00,  "openai", "gpt-4.1"),
    "gpt-4.1-mini":      ModelPricing(0.40,    1.60,  "openai", "gpt-4.1-mini"),
    "gpt-4.1-nano":      ModelPricing(0.10,    0.40,  "openai", "gpt-4.1-nano"),
    "gpt-4o":            ModelPricing(2.50,   10.00,  "openai", "gpt-4o"),
    "gpt-4o-mini":       ModelPricing(0.15,    0.60,  "openai", "gpt-4o-mini"),
    "gpt-4-turbo":       ModelPricing(10.00,  30.00,  "openai", "gpt-4-turbo"),
    "gpt-4":             ModelPricing(30.00,  60.00,  "openai", "gpt-4"),
    "gpt-3.5-turbo":     ModelPricing(0.50,    1.50,  "openai", "gpt-3.5-turbo"),
    "o1":                ModelPricing(15.00,  60.00,  "openai", "o1"),
    "o1-mini":           ModelPricing(3.00,   12.00,  "openai", "o1-mini"),
    "o1-preview":        ModelPricing(15.00,  60.00,  "openai", "o1-preview"),
    "o3-mini":           ModelPricing(1.10,    4.40,  "openai", "o3-mini"),
    "o3":                ModelPricing(2.00,    8.00,  "openai", "o3"),

    # ─── Google Gemini ───
    "gemini-2.5-pro":    ModelPricing(1.25,   10.00,  "gemini", "gemini-2.5-pro"),
    "gemini-2.5-flash":  ModelPricing(0.30,    2.50,  "gemini", "gemini-2.5-flash"),
    "gemini-2.5-flash-lite": ModelPricing(0.075, 0.30, "gemini", "gemini-2.5-flash-lite"),
    "gemini-2.0-flash":  ModelPricing(0.10,    0.40,  "gemini", "gemini-2.0-flash"),
    "gemini-2.0-flash-lite": ModelPricing(0.075, 0.30, "gemini", "gemini-2.0-flash-lite"),
    "gemini-1.5-pro":    ModelPricing(1.25,    5.00,  "gemini", "gemini-1.5-pro"),
    "gemini-1.5-flash":  ModelPricing(0.075,  0.30,  "gemini", "gemini-1.5-flash"),
    "gemini-1.5-flash-8b": ModelPricing(0.0375, 0.15, "gemini", "gemini-1.5-flash-8b"),

    # ─── Mistral ───
    "mistral-large":     ModelPricing(2.00,    6.00,  "mistral", "mistral-large"),
    "mistral-medium":    ModelPricing(0.70,    2.10,  "mistral", "mistral-medium"),
    "mistral-small":     ModelPricing(0.20,    0.60,  "mistral", "mistral-small"),
    "mistral-7b":        ModelPricing(0.06,    0.18,  "mistral", "mistral-7b"),
    "ministral-8b":      ModelPricing(0.04,    0.10,  "mistral", "ministral-8b"),
    "leanstral":         ModelPricing(0.10,    0.30,  "mistral", "leanstral"),
    "codestral":         ModelPricing(0.20,    0.60,  "mistral", "codestral"),
    "pixtral":           ModelPricing(0.20,    0.60,  "mistral", "pixtral"),

    # ─── Groq (hosted open models) ───
    "gpt-oss-120b":      ModelPricing(0.037,  0.17,  "groq", "gpt-oss-120b"),
    "gpt-oss-20b":       ModelPricing(0.015,  0.075, "groq", "gpt-oss-20b"),
    "qwen-27b":          ModelPricing(0.04,   0.30,  "groq", "qwen-27b"),
    "qwen-32b":          ModelPricing(0.04,   0.30,  "groq", "qwen-32b"),
    "llama-3.1-70b":     ModelPricing(0.09,   0.40,  "groq", "llama-3.1-70b"),
    "llama-3.1-8b":      ModelPricing(0.05,   0.10,  "groq", "llama-3.1-8b"),
    "llama-3.3-70b":     ModelPricing(0.09,   0.40,  "groq", "llama-3.3-70b"),
    "mixtral-8x7b":      ModelPricing(0.06,   0.18,  "groq", "mixtral-8x7b"),
    "gemma2-9b":         ModelPricing(0.02,   0.02,  "groq", "gemma2-9b"),

    # ─── NVIDIA (NIM) ───
    "nemotron-3-ultra":  ModelPricing(0.005,  0.015, "nvidia", "nemotron-3-ultra"),
    "nemotron-4-340b":   ModelPricing(0.005,  0.015, "nvidia", "nemotron-4-340b"),
    "llama-3.1-nemotron-70b": ModelPricing(0.005, 0.015, "nvidia", "llama-3.1-nemotron-70b"),

    # ─── OpenRouter (aggregator) ───
    # Free tier models
    "deepseek/deepseek-r1:free":        ModelPricing(0.0, 0.0, "openrouter", "deepseek/deepseek-r1:free", is_free=True),
    "meta-llama/llama-3.1-8b-instruct:free": ModelPricing(0.0, 0.0, "openrouter", "meta-llama/llama-3.1-8b-instruct:free", is_free=True),
    "google/gemma-2-9b-it:free":        ModelPricing(0.0, 0.0, "openrouter", "google/gemma-2-9b-it:free", is_free=True),
    "microsoft/phi-3-mini-128k-instruct:free": ModelPricing(0.0, 0.0, "openrouter", "microsoft/phi-3-mini-128k-instruct:free", is_free=True),
    # Paid models (sample - OpenRouter passes through provider pricing)
    "anthropic/claude-3.5-sonnet":      ModelPricing(3.00,  15.00, "openrouter", "anthropic/claude-3.5-sonnet"),
    "anthropic/claude-3.5-haiku":       ModelPricing(0.25,  1.25,  "openrouter", "anthropic/claude-3.5-haiku"),
    "anthropic/claude-3-opus":          ModelPricing(15.00, 75.00, "openrouter", "anthropic/claude-3-opus"),
    "meta-llama/llama-3.1-405b-instruct": ModelPricing(2.70,  2.70,  "openrouter", "meta-llama/llama-3.1-405b-instruct"),
    "meta-llama/llama-3.1-70b-instruct": ModelPricing(0.88,  0.88,  "openrouter", "meta-llama/llama-3.1-70b-instruct"),
    "meta-llama/llama-3.1-8b-instruct":  ModelPricing(0.18,  0.18,  "openrouter", "meta-llama/llama-3.1-8b-instruct"),
    "google/gemini-pro-1.5":            ModelPricing(1.25,  5.00,  "openrouter", "google/gemini-pro-1.5"),
    "google/gemini-flash-1.5":          ModelPricing(0.075, 0.30,  "openrouter", "google/gemini-flash-1.5"),

    # ─── Hugging Face (Inference Endpoints) ───
    # Typically billed per hour, but some per-token endpoints exist
    # Using approximate per-token equivalents for serverless inference
    "hf-serverless":     ModelPricing(0.10,  0.10,  "huggingface", "serverless"),

    # ─── DeepSeek (direct API) ───
    "deepseek-chat":     ModelPricing(0.14,  0.28,  "deepseek", "deepseek-chat"),
    "deepseek-coder":    ModelPricing(0.14,  0.28,  "deepseek", "deepseek-coder"),
    "deepseek-r1":       ModelPricing(0.55,  2.19,  "deepseek", "deepseek-r1"),

    # ─── Anthropic (direct API) ───
    "claude-3.5-sonnet": ModelPricing(3.00,  15.00, "anthropic", "claude-3.5-sonnet"),
    "claude-3.5-haiku":  ModelPricing(0.25,  1.25,  "anthropic", "claude-3.5-haiku"),
    "claude-3-opus":     ModelPricing(15.00, 75.00, "anthropic", "claude-3-opus"),
    "claude-3-sonnet":   ModelPricing(3.00,  15.00, "anthropic", "claude-3-sonnet"),
    "claude-3-haiku":    ModelPricing(0.25,  1.25,  "anthropic", "claude-3-haiku"),

    # ─── Cohere ───
    "command-r-plus":    ModelPricing(2.50,  10.00, "cohere", "command-r-plus"),
    "command-r":         ModelPricing(0.50,  1.50,  "cohere", "command-r"),
    "command-light":     ModelPricing(0.15,  0.60,  "cohere", "command-light"),

    # ─── Perplexity ───
    "sonar-large":       ModelPricing(1.00,  1.00,  "perplexity", "sonar-large"),
    "sonar-small":       ModelPricing(0.20,  0.20,  "perplexity", "sonar-small"),
    "sonar-huge":        ModelPricing(5.00,  5.00,  "perplexity", "sonar-huge"),

    # ─── Together AI ───
    "together-llama-3.1-405b": ModelPricing(1.80,  1.80,  "together", "llama-3.1-405b"),
    "together-llama-3.1-70b":  ModelPricing(0.88,  0.88,  "together", "llama-3.1-70b"),
    "together-llama-3.1-8b":   ModelPricing(0.18,  0.18,  "together", "llama-3.1-8b"),
    "together-mixtral-8x7b":   ModelPricing(0.60,  0.60,  "together", "mixtral-8x7b"),
    "together-qwen-2.5-72b":   ModelPricing(0.90,  0.90,  "together", "qwen-2.5-72b"),

    # ─── Fireworks AI ───
    "fireworks-llama-3.1-405b": ModelPricing(2.00,  2.00,  "fireworks", "llama-3.1-405b"),
    "fireworks-llama-3.1-70b":  ModelPricing(0.90,  0.90,  "fireworks", "llama-3.1-70b"),
    "fireworks-llama-3.1-8b":   ModelPricing(0.20,  0.20,  "fireworks", "llama-3.1-8b"),

    # ─── xAI ───
    "grok-2":            ModelPricing(2.00,  10.00, "xai", "grok-2"),
    "grok-2-mini":       ModelPricing(0.30,  0.60,  "xai", "grok-2-mini"),
    "grok-1":            ModelPricing(5.00,  15.00, "xai", "grok-1"),

    # ─── Local / Ollama / LM Studio (FREE) ───
    "ollama":            ModelPricing(0.0,   0.0,   "local", "ollama", is_free=True),
    "lmstudio":          ModelPricing(0.0,   0.0,   "local", "lmstudio", is_free=True),
    "local":             ModelPricing(0.0,   0.0,   "local", "local", is_free=True),
}


# ─── Provider Default Fallbacks (used when model not in table) ───
PROVIDER_DEFAULTS: Dict[str, ModelPricing] = {
    "openai":      ModelPricing(2.50,  10.00, "openai", "default"),
    "azure":       ModelPricing(2.50,  10.00, "azure", "default"),
    "gemini":      ModelPricing(0.10,  0.40,  "gemini", "default"),
    "mistral":     ModelPricing(0.20,  0.60,  "mistral", "default"),
    "groq":        ModelPricing(0.05,  0.10,  "groq", "default"),
    "nvidia":      ModelPricing(0.005, 0.015, "nvidia", "default"),
    "openrouter":  ModelPricing(0.50,  1.50,  "openrouter", "default"),
    "huggingface": ModelPricing(0.10,  0.10,  "huggingface", "default"),
    "deepseek":    ModelPricing(0.14,  0.28,  "deepseek", "default"),
    "anthropic":   ModelPricing(3.00,  15.00, "anthropic", "default"),
    "cohere":      ModelPricing(0.50,  1.50,  "cohere", "default"),
    "perplexity":  ModelPricing(1.00,  1.00,  "perplexity", "default"),
    "together":    ModelPricing(0.88,  0.88,  "together", "default"),
    "fireworks":   ModelPricing(0.90,  0.90,  "fireworks", "default"),
    "xai":         ModelPricing(2.00,  10.00, "xai", "default"),
    "local":       ModelPricing(0.0,   0.0,   "local", "default", is_free=True),
}


# ─── Model Aliases (normalize common variations) ───
MODEL_ALIASES: Dict[str, str] = {
    # OpenAI
    "gpt-4o-2024-08-06": "gpt-4o",
    "gpt-4o-2024-05-13": "gpt-4o",
    "gpt-4o-mini-2024-07-18": "gpt-4o-mini",
    "gpt-4-turbo-2024-04-09": "gpt-4-turbo",
    "gpt-4-0125-preview": "gpt-4-turbo",
    "gpt-4-1106-preview": "gpt-4-turbo",
    "gpt-3.5-turbo-0125": "gpt-3.5-turbo",
    "gpt-3.5-turbo-1106": "gpt-3.5-turbo",
    # Gemini
    "gemini-1.5-pro-latest": "gemini-1.5-pro",
    "gemini-1.5-flash-latest": "gemini-1.5-flash",
    "gemini-2.0-flash-exp": "gemini-2.0-flash",
    # Mistral
    "mistral-large-latest": "mistral-large",
    "mistral-small-latest": "mistral-small",
    # Groq
    "llama3-70b-8192": "llama-3.1-70b",
    "llama3-8b-8192": "llama-3.1-8b",
    "mixtral-8x7b-32768": "mixtral-8x7b",
    "gemma2-9b-it": "gemma2-9b",
    # OpenRouter free tier patterns
    "deepseek-r1:free": "deepseek/deepseek-r1:free",
    "llama-3.1-8b:free": "meta-llama/llama-3.1-8b-instruct:free",
    "gemma-2-9b:free": "google/gemma-2-9b-it:free",
    "phi-3-mini:free": "microsoft/phi-3-mini-128k-instruct:free",
}


def normalize_model_name(model_name: str) -> str:
    """Normalize model name for lookup (lowercase, strip versions, apply aliases)."""
    if not model_name:
        return ""
    normalized = model_name.strip().lower()
    # Remove common version suffixes
    for suffix in ["-latest", "-preview", "-exp", "-instruct", "-it", "-chat"]:
        if normalized.endswith(suffix):
            normalized = normalized[: -len(suffix)]
    # Apply aliases
    return MODEL_ALIASES.get(normalized, normalized)


def get_pricing(model_name: str, provider: str = "") -> ModelPricing:
    """
    Get pricing for a model.
    Lookup order: exact match → normalized match → provider default → FREE default.
    """
    if not model_name:
        return PROVIDER_DEFAULTS.get(provider.lower(), PROVIDER_DEFAULTS["local"])

    # 1. Exact match
    if model_name in PRICING_TABLE:
        return PRICING_TABLE[model_name]

    # 2. Normalized match
    normalized = normalize_model_name(model_name)
    if normalized in PRICING_TABLE:
        return PRICING_TABLE[normalized]

    # 3. Provider default
    provider_key = provider.lower() if provider else ""
    if provider_key in PROVIDER_DEFAULTS:
        return PROVIDER_DEFAULTS[provider_key]

    # 4. Check if model name contains provider hint
    for prov_key in PROVIDER_DEFAULTS:
        if prov_key in model_name.lower():
            return PROVIDER_DEFAULTS[prov_key]

    # 5. Ultimate fallback - assume local/free
    return PROVIDER_DEFAULTS["local"]


def calculate_cost(input_tokens: int, output_tokens: int, pricing: ModelPricing) -> Tuple[float, float, float]:
    """
    Calculate cost from token counts and pricing.
    Returns: (input_cost, output_cost, total_cost) in USD.
    """
    if pricing.is_free or (pricing.input_price == 0 and pricing.output_price == 0):
        return 0.0, 0.0, 0.0

    input_cost = (input_tokens / 1_000_000) * pricing.input_price
    output_cost = (output_tokens / 1_000_000) * pricing.output_price
    total_cost = input_cost + output_cost
    return input_cost, output_cost, total_cost


def calculate_cost_by_model(input_tokens: int, output_tokens: int, model_name: str, provider: str = "") -> dict:
    """
    Convenience wrapper for turn_logger.py - accepts model name string.
    Returns dict with input_cost, output_cost, total_cost.
    """
    pricing = get_pricing(model_name, provider)
    input_cost, output_cost, total_cost = calculate_cost(input_tokens, output_tokens, pricing)
    return {
        "input_cost": input_cost,
        "output_cost": output_cost,
        "total_cost": total_cost,
    }


def format_cost(cost: float) -> str:
    """Format cost for display."""
    if cost == 0:
        return "$0.000000"
    if cost < 0.0001:
        return f"${cost:.8f}"
    if cost < 0.001:
        return f"${cost:.6f}"
    if cost < 0.01:
        return f"${cost:.5f}"
    if cost < 1:
        return f"${cost:.4f}"
    return f"${cost:.2f}"


def format_cost_detailed(input_cost: float, output_cost: float, total_cost: float) -> str:
    """Format detailed cost breakdown."""
    lines = [
        f"  Input Cost       : {format_cost(input_cost)}",
        f"  Output Cost      : {format_cost(output_cost)}",
        f"  Total Cost       : {format_cost(total_cost)}",
    ]
    return "\n".join(lines)


# ─── Convenience function for agent.py integration ───
def get_cost_breakdown(model_name: str, provider: str, input_tokens: int, output_tokens: int) -> dict:
    """
    One-stop function for agent.py to get formatted cost info.
    Returns dict with all formatted strings ready for printing.
    """
    pricing = get_pricing(model_name, provider)
    input_cost, output_cost, total_cost = calculate_cost(input_tokens, output_tokens, pricing)

    return {
        "model_name": model_name,
        "provider": pricing.provider,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "input_cost": input_cost,
        "output_cost": output_cost,
        "total_cost": total_cost,
        "formatted_input_cost": format_cost(input_cost),
        "formatted_output_cost": format_cost(output_cost),
        "formatted_total_cost": format_cost(total_cost),
        "cost_breakdown": format_cost_detailed(input_cost, output_cost, total_cost),
        "is_free": pricing.is_free,
        "pricing_source": "exact" if model_name in PRICING_TABLE or normalize_model_name(model_name) in PRICING_TABLE else "provider_default" if provider.lower() in PROVIDER_DEFAULTS else "fallback",
    }


if __name__ == "__main__":
    # Quick self-test
    test_cases = [
        ("gpt-5.5", "openai", 100000, 50000),
        ("gemini-2.5-flash", "gemini", 100000, 50000),
        ("gpt-oss-120b", "groq", 100000, 50000),
        ("deepseek/deepseek-r1:free", "openrouter", 100000, 50000),
        ("unknown-model", "openai", 100000, 50000),
        ("local-llama", "ollama", 100000, 50000),
    ]

    print("=" * 60)
    print("PRICING MODULE SELF-TEST")
    print("=" * 60)
    for model, provider, in_tok, out_tok in test_cases:
        result = get_cost_breakdown(model, provider, in_tok, out_tok)
        print(f"\nModel: {model} | Provider: {provider}")
        print(f"  Tokens: {in_tok:,} in + {out_tok:,} out = {result['total_tokens']:,} total")
        print(f"  Source: {result['pricing_source']} | Free: {result['is_free']}")
        print(result['cost_breakdown'])
    print("\n" + "=" * 60)
    print("SELF-TEST COMPLETE")
    print("=" * 60)