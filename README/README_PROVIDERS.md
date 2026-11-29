# Provider Limits, Issues, and Free Plans

> **Mission:** Reference card for LLM provider quotas, error codes, free tiers, and mitigation strategies. Updated per operational observation.

---

## Current Observed Issues / Limits

| Provider | Mode / Model / Key | Observed Issue | Limit / Quota Details | Notes / Action |
|---|---|---|---|---|
| OpenRouter | `globalOpenRouter01` | Slow token generation | Not specified | General performance issue observed |
| Google Gemini | `globalGemini01` / `gemini-3.6-flash` | `429 RESOURCE_EXHAUSTED` | `5` free-tier generate-content requests per minute | Switch to `globalGemini02` (`gemini-3.5-flash-lite`) or retry after ~7s; upgrade plan or use local Ollama |
| Google Gemini | `globalGemini02` / `gemini-3.5-flash-lite` | `429 RESOURCE_EXHAUSTED` | `15` free-tier generate-content requests per minute per project per model | Retry suggested after ~16s; check billing/quota dashboard |
| Groq | Session total | Token limit reached risk | `8000` tokens per session | Keep prompts/responses short |
| Groq | `qwen/qwen3.8-27b` | Input token rate limit | `7000` input tokens per minute (ITPM) | Reduce prompt size |
| Groq | `openai/gpt-oss-120b` | Request too large / TPM exceeded | TPM limit `8000`, requested `9332` | Reduce message size and retry |
| OpenRouter | `globalOpenRouter02` | `429 Rate limit exceeded` | `50` requests per day on free tier | Add credits or wait for daily reset |
| Mistral AI | `mistral-small-latest` | `429 Rate limit exceeded` | Limit not specified in error | Temporary throttling / retry later |

---

## Free Gemini API Tier Strategy & Workarounds

When using the **Free Tier** of Google Gemini API (such as Google AI Studio free keys), you encounter strict limits like:
```
langchain_google_genai.chat_models.GoogleRateLimitError: Error calling model 'gemini-3.6-flash' (RESOURCE_EXHAUSTED): 429 RESOURCE_EXHAUSTED.
```

- **Free Tier Limits:** 5 requests/min for `gemini-3.6-flash`, 15 requests/min for `gemini-3.5-flash-lite`.
- **Mitigation:**
  1. Use `globalGemini02` (`gemini-3.5-flash-lite`) as a higher-rate fallback.
  2. Implement automatic retry backoff (waiting ~7s to 16s as specified in `RetryInfo`).
  3. Switch to free local models via Ollama or Groq free tier when quota is exhausted.

---

## Free Plans Available

| Provider | Free Plan Status | Summary | Link |
|---|---|---|---|
| Google AI Studio (Gemini) | Available | High-rate-limit free API tier for Gemini Flash / Flash-Lite style models without upfront payment | https://ai.google.dev/gemini-api/docs/api-key?authuser=1 |
| Groq Cloud | Available | High-speed inference with free usage for open models | https://console.groq.com/keys |
| OpenRouter | Available | Aggregates many models, including models with `:free` suffix | https://openrouter.ai/workspaces/default/keys |
| Mistral AI (La Plateforme) | Available | Free tier for testing models like Mistral Small / Codestral / Nemo | https://admin.mistral.ai/organization/api-keys |

---

## Free Plans Not Available / Limited

| Provider | Status | Notes | Link |
|---|---|---|---|
| OpenAI / ChatGPT API | No free API plan | Paid API access required | https://platform.openai.com/api-keys |
| Hugging Face Serverless Inference | Limited / noted separately | Mentioned as exposing free endpoints for some open-source models | https://huggingface.co/ |

---

## Signup / Access Issues

| Provider | Issue | Notes |
|---|---|---|
| Alibaba Cloud Model Studio (DashScope) | Credit card required | Trial quota (~1 million free tokens for Qwen family) mentioned, but signup blocked by card requirement |

---

## Not Yet Tested

| Provider | Notes |
|---|---|
| Cerebras Cloud | Ultra-fast inference with daily free developer quotas for Llama models |
| SambaNova Systems | Free developer allocation for Llama 3.1 series |
| Cloudflare Workers AI | Free daily serverless GPU allocation |
| Cohere | Free developer tier for Command R and Embed APIs |
| GitHub Models | Free API rate limits via GitHub account |
| Ollama (Self-Hosted) | 100% free local OpenAI-compatible API on your own hardware |

---

## Raw Error Notes (For Debugging)

- **Gemini (`gemini-3.5-flash-lite`):** quota exceeded for `generativelanguage.googleapis.com/generate_content_free_tier_requests`, limit `15`, retry after about `16s`.
- **Groq `qwen/qwen3.8-27b`:** input token limit `7000` ITPM.
- **Groq `openai/gpt-oss-120b`:** TPM limit `8000`, request used `9332` tokens.
- **OpenRouter free tier:** `50` requests/day observed for the current free-model daily bucket.
- **Mistral `mistral-small-latest`:** HTTP `429` rate limited.

---

*Extracted from main README — Maintained by RPI Tactical AI*