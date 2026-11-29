# Model Benchmarks & Testing Results

> **Mission:** Empirical performance data for Gemini models (tested 2026-10-05 via `Testing/testGemini.py`). Run tests with: `python Testing/testGemini.py` (requires `GOOGLE_API_KEY` in `~/.bashrc`).

---

## Gemini Models — Working (9)

| Model | Latency | Notes |
|---|---|---|
| `gemini-3.5-flash-lite` | 1.0s | **Fastest** |
| `gemini-3.1-flash-lite` | 1.2s | |
| `gemini-3-flash-preview` | 1.4s | |
| `gemini-3.1-flash-lite-preview` | 1.6s | |
| `gemini-flash-lite-latest` | 1.9s | |
| `gemini-robotics-er-2-preview` | 1.9s | Specialized (robotics, 131k context) |
| `gemini-3.6-flash` | 2.9s | **Current default** in `agent.py` / `LLM/llm.py` |
| `gemini-flash-latest` | 5.0s | |
| `gemini-3.5-flash` | 12.5s | Sometimes 503 (high demand) |

---

## Gemini Models — Not Working (32)

| Category | Models |
|---|---|
| **503 High Demand** | `gemini-3.7-flash`, `gemini-3.8-flash` |
| **429 Quota Exceeded** | `gemini-pro-latest`, `gemini-3.1-pro-preview(-customtools)`, `*-image` models, `gemini-omni-*`, `gemini-2.5-computer-use-preview`, `gemini-2.5-pro-preview-tts` |
| **404 Retired / Not Found** | All 2.5 / 2.0 / 1.5 models, `gemini-3-pro(-preview)`, `gemini-3-flash`, `gemini-3.5-pro`, `gemini-1.5-pro-latest` |
| **Empty Reply (Audio)** | `*-tts`, `gemini-3.5-transcribe` |

> **Note:** Thinking models need `max_tokens >= ~1024`, or they return an empty reply.

---

## Comparison & Recommendation (Plan → Review → Execute)

**Test Protocol:**
- Tool calling: single / 3 parallel / reasoning → all 9 working models passed
- System prompt: "plan first, no tools until 'execute'"
- Task: backup `finance.csv` with timestamp, keep 5 newest, cron Sun 9pm

| Model | Plan Time | Tools Before Execute? | Plan Quality | Execution |
|---|---|---|---|---|
| `gemini-3.6-flash` | 10.0s | No | **Best**: full script + test step + no-duplicate cron; 1 bash bug (empty else) | Ran plan in 1 shell call |
| `gemini-3.5-flash-lite` | 2.4s | No | Good: full script + test step + risks; cron appended without dedupe | Ran plan in 1 shell call |
| `gemini-3.1-flash-lite` | 2.1s | No | Vague: no exact script, `/home/<user>` placeholder | Only ran `mkdir` |
| `gemini-3-flash-preview` | 6.3s | No | Exact command per step | Followed step-by-step (4 calls), but made up `/home/pi` path |
| `gemini-flash-latest` | — | — | 503 high demand | — |

---

## Use Cases & Recommendations

| Model | Use Case |
|---|---|
| `gemini-3.6-flash` | **Default**; planning + complex tool tasks |
| `gemini-3.5-flash-lite` | **Fast mode**; quick Q&A, simple tools (~1-2s) |
| `gemini-3.1-flash-lite` | **Avoid** — plans too vague to review |
| `*-preview` / `*-latest` / `robotics-er` | **Avoid** — get retired / silently change / specialised |
| `gemini-3.5-flash` | **Avoid** — slow (10-23s) + 503s |

**Preferred:**
- **Primary:** `gemini-3.6-flash` (mode-llm `globalGemini01`, now default in `UI/config.py`)
- **Fallback:** `gemini-3.5-flash-lite` (mode-llm `globalGemini02`)

---

## Additional Provider Modes (Configured)

| Mode | Model | Provider | Endpoint | Auth |
|---|---|---|---|---|
| `globalGroq01` | `openai/gpt-oss-120b` | Groq | `https://api.groq.com/openai/v1` | `GROQ_API_KEY` |
| `globalGroq02` | `qwen/qwen3.8-27b` | Groq | `https://api.groq.com/openai/v1` | `GROQ_API_KEY` |
| `globalOpenRouter01` | `nvidia/nemotron-3-ultra:free` | OpenRouter | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` |
| `globalOpenRouter02` | `nvidia/nemotron-3.5-lightning:free` | OpenRouter | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` |

---

## ⚠️ Caveats

- Even `gemini-3.6-flash` wrote a bash syntax error (empty `else` block)
- `gemini-3-flash-preview` invented a non-existent path (`/home/pi`)
- **Always review plan + keep HITL approval enabled**

---

*Extracted from main README — Maintained by RPI Tactical AI*