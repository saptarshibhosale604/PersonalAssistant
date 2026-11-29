# Architecture Decision Records (ADRs) & Tactical Matrices

> **Mission:** Document strategic model selections, trade-offs, and architectural rationale. Immutable once recorded.

---

## ADR-001: Primary LLM Selection — Nemotron-3-Ultra vs Gemini 3.5 Flash-Lite

**Date:** 2026-10-05  
**Status:** ACCEPTED  
**Decider:** General SSB (advised by RPI)

---

### 📊 Tactical Decision Matrix

| **Mission Profile** | **Recommended Asset** | **Confidence** |
|---------------------|----------------------|----------------|
| Sovereign LLM for classified reasoning | **NEMOTRON-3-ULTRA** | ⭐⭐⭐⭐⭐ |
| Multimodal document intelligence pipeline | **GEMINI 3.5 FLASH-LITE** | ⭐⭐⭐⭐⭐ |
| Code generation platform (internal) | **NEMOTRON-3-ULTRA** | ⭐⭐⭐⭐⭐ |
| High-volume customer support bot | **GEMINI 3.5 FLASH-LITE** | ⭐⭐⭐⭐ |
| Legal contract analysis (100K+ tokens) | **NEMOTRON-3-ULTRA** | ⭐⭐⭐⭐⭐ |
| Video content moderation / summarization | **GEMINI 3.5 FLASH-LITE** | ⭐⭐⭐⭐⭐ |
| Research agent with tool use | **NEMOTRON-3-ULTRA** (fine-tune) | ⭐⭐⭐⭐ |
| Long-term strategic AI independence | **NEMOTRON-3-ULTRA** | ⭐⭐⭐⭐⭐ |
| Startup MVP, zero infra budget | **GEMINI 3.5 FLASH-LITE** | ⭐⭐⭐⭐⭐ |

---

### ⚔️ Quick-Reference: When to Deploy Each

#### ✅ Deploy Nemotron-3-Ultra-550B-A55B When:
- **Maximum reasoning depth** required (complex math, logic, multi-step planning)
- **Code generation / refactoring / analysis** at frontier level (43 languages)
- **1M-token context retrieval** (entire repos, legal corpora, research archives)
- **RULER / long-context benchmarks** matter
- **Self-hosting mandatory** (air-gapped, compliance, data sovereignty)
- **Fine-tuning / continued pre-training** on proprietary data
- **Open-weight auditability** required
- **Multilingual** (12 languages) + code-heavy workloads

#### ✅ Deploy Gemini 3.5 Flash-Lite When:
- **Multimodal input** (images, video, audio, PDF) — **non-negotiable**
- **Ultra-low latency** critical (real-time chat, edge inference feel)
- **Massive throughput** at minimal cost (millions of requests/day)
- **Sub-agent / multi-agent orchestration** (lightweight tool calls)
- **Document parsing / OCR / extraction** at scale
- **Zero infrastructure** — serverless, pay-per-token
- **Google Cloud ecosystem** integration (Vertex AI, BigQuery, Workflows)
- **Rapid prototyping** — free tier, instant API access
- **Cost-sensitive high-volume** (classification, translation, summarization)

---

### 🏆 Final Verdict Summary

| **Criterion** | **Winner** |
|---------------|------------|
| Raw Intelligence (Reasoning/Coding/Math) | 🏆 **NEMOTRON-3-ULTRA** |
| Long-Context Mastery (1M tokens) | 🏆 **NEMOTRON-3-ULTRA** (RULER SOTA) |
| Multimodal Capability | 🏆 **GEMINI 3.5 FLASH-LITE** (only option) |
| Latency / Throughput / Cost Efficiency | 🏆 **GEMINI 3.5 FLASH-LITE** |
| Deployment Freedom / Sovereignty | 🏆 **NEMOTRON-3-ULTRA** |
| Time-to-Production (Zero Infra) | 🏆 **GEMINI 3.5 FLASH-LITE** |
| Customization / Fine-Tuning | 🏆 **NEMOTRON-3-ULTRA** |
| Agentic Sub-Task Orchestration | 🏆 **GEMINI 3.5 FLASH-LITE** |

---

### 🔑 Key Architectural Differences

| **Parameter** | **Nemotron-3-Ultra** | **Gemini 3.5 Flash-Lite** |
|---------------|----------------------|---------------------------|
| **Total Parameters** | **550 Billion** | Undisclosed (<100B active est.) |
| **Active Parameters** | **55 Billion** (MoE) | Dense / efficient |
| **Architecture** | Hybrid Mamba-Transformer MoE + MTP + NVFP4 | Natively Multimodal Transformer |
| **Context Window** | **1,000,000 tokens** | **1,000,000 tokens** |
| **License** | **OPEN WEIGHTS** (NVIDIA Open Model License) | **PROPRIETARY** (API-only) |
| **Multimodal** | ❌ Text-only | ✅ Text, Image, Video, Audio, PDF |
| **Self-Host** | ✅ Full support (H100×4-8) | ❌ Impossible |
| **Fine-Tuning** | ✅ Full control (LoRA, full FT) | ❌ Not available |
| **API Cost (blended 3:1)** | ~$1.20 / 1M tokens | ~$0.85 / 1M tokens |
| **Free Tier** | Via NVIDIA NIM / partners | **Generous Google AI Studio free tier** |

---

### ⚠️ Critical Limitations

**Nemotron-3-Ultra:**
- ❌ No native multimodality — requires external vision pipeline
- ❌ Heavy hardware: 550B params = 4-8× H100 80GB minimum
- ❌ Agentic tool-use benchmark rank low (#111/131)
- ❌ Humanities/law MMLU sub-categories weaker vs proprietary SOTA

**Gemini 3.5 Flash-Lite:**
- ❌ Vendor lock-in — Google Cloud only, no self-host
- ❌ No fine-tuning — distillation only
- ❌ Reasoning mode adds latency/tokens
- ❌ Deprecation risk — Flash 3.5 already superseded by 3.6/3.8
- ❌ Data residency subject to Google's terms

---

## ADR-002: Local-First Architecture with Docker

**Date:** 2025-11-XX  
**Status:** ACCEPTED

**Decision:** Deploy on Raspberry Pi via Docker with Ollama for local models. Cloud APIs as fallback.

**Rationale:**
- Data sovereignty (PII never leaves device)
- Offline capability
- Cost control (no per-token charges for local)
- Hardware acceleration via Pi GPU (limited but usable)

**Consequences:**
- Limited compute for large local models (max ~7B params quantized)
- Model management via Ollama
- Docker volume persistence for model weights

---

## ADR-003: Human-in-the-Loop (HITL) Tool Policy

**Date:** 2025-12-05  
**Status:** ACCEPTED

**Decision:** All destructive / external tools require explicit user approval. Configurable per-mode via `TOOL_INTERRUPT_POLICY`.

**Rationale:**
- Prevent accidental file deletion, API calls, git pushes
- Audit trail for compliance
- User retains agency

**Implementation:**
- `mode_config.json` defines `interrupt: true/false` per tool
- CLI prompts: `Is this approved or rejected? (Default: approved)`
- Web UI: modal confirmation

---

## ADR-004: Plan-First Execution Mode (`/plan` → `/implement`)

**Date:** 2026-XX-XX  
**Status:** PROPOSED

**Decision:** Introduce `/plan` command that generates implementation plan only (no tools), saves to `./Plan/`. `/implement` executes approved plan.

**Rationale:**
- Reduces risk of runaway agent actions
- Enables code review before execution
- Aligns with "plan → review → execute" workflow validated in Gemini benchmarks

---

*Extracted from main README — Maintained by RPI Tactical AI*