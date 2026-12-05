# Personal Assistant - RPI Tactical AI

> Mission: Local-first, multi-LLM personal assistant with tool-calling, context memory, and human-in-the-loop control. Deployed on Raspberry Pi via Docker.

---

## Quick Start

```bash
# Clone & configure
git clone <repo> && cd PersonalAssistant
cp .env.example .env   # Add your API keys

# Build & run (CLI)
docker build -t personal_assistant .
docker run -d --rm -v ollama:/root/.ollama -v $(pwd):/root/ProjectRpi -p 11434:11434 --name ollamaLocal personal_assistant
docker exec -it ollamaLocal /bin/sh -c '. /root/.profile; python /App/UI/cli.py'

# Build & run (Web UI)
docker run -d --rm -v ollama:/root/.ollama -v $(pwd):/root/ProjectRpi -p 5001:5001 --name webui personal_assistant
docker exec -it webui /bin/sh -c '. /root/.profile; python /App/UI/WebApp/app.py'
# Access at http://<host>:5001/
```

## Tech Stack
- Hardware: Raspberry Pi 4/5
- Runtime: Docker, Python 3.11+
- Framework: LangChain, LangGraph
- LLMs: Gemini, Groq, Mistral, OpenRouter, Ollama (local)
- Storage: SQLite, JSON, CSV

## Key Features
- Multi-LLM routing (/llm command) with per-model tool policies
- Human-in-the-loop (HITL) approval for sensitive tools
- Persistent conversation memory (SQLite checkpointer)
- /plan -> /implement workflow for safe code generation
- Web UI (Flask, synchronous request/response) + CLI + headless modes

---

## Directory Mapping & Architecture

```text
PersonalAssistant/
├── README/                      # Organized documentation & guides (see Index below)
├── Langchain/                   # Core agent engine, memory, security & tools
│   ├── Memory/                  # Conversation checkpointers & state storage
│   ├── Security/                # PII protection & encryption guards
│   ├── Skills/                  # Specialized agent skill prompts & templates
│   └── Tools/                   # Modular toolkits (Maps, Gmail, Calendar, SQL, etc.)
│       ├── ToolCronRemainder/   # Scheduled reminders
│       ├── ToolReminder/        # Task reminder management
│       ├── ToolsAskCloud/       # Cloud LLM query interface
│       ├── ToolsBlackboard/     # Interactive whiteboard / Excalidraw integration
│       ├── ToolsBrowserAutomation/ # Web scraping & browser control
│       ├── ToolsDocumentConverter/ # PDF/Doc processing
│       ├── ToolsFinanceAssist/  # Financial CSV & budget analysis
│       ├── ToolsGoogleWorkspace/# Gmail & Calendar toolkits
│       ├── ToolsJobSwitchAssist/# Job application tracking & PII
│       ├── ToolsProjectBuilder/ # Code generation & scaffold builders
│       └── ToolsSqlDatabase/    # SQLite database query toolkit
├── UI/                          # Interfaces (CLI, Web App, WhatsApp, Extractors)
│   ├── WebApp/                  # Flask web dashboard
│   ├── WhatsApp/                # WhatsApp integration channel
│   └── InfoExtractor/           # Structured data extraction utility
├── CloudPII/                    # Secure local data & PII (synced via MEGAcmd)
├── DockerCustomImage/           # Custom Docker build configs
├── SpeechToText/                # Vosk & online speech recognition
├── TextToSpeech/                # Piper (neural local) & gTTS engines
├── Plan/                        # Tactical implementation plans & workflows
├── Log/                         # Execution logs & debugging outputs
├── UserContext/                 # User profile & memory stores
├── Script/                      # Helper automation scripts
└── LocalTesting/                # Sandbox & experimental test scripts
```

---

## Documentation Index

### Core Project Documentation
| Document | Purpose |
|----------|---------|
| [`README/README_PROVIDERS.md`](README/README_PROVIDERS.md) | API limits, quotas, free tiers, error codes per provider |
| [`README/README_DEPLOYMENT.md`](README/README_DEPLOYMENT.md) | Docker, CLI, Web App, SSH, platform-specific runbooks |
| [`README/README_DEVELOPMENT.md`](README/README_DEVELOPMENT.md) | Windows/Linux setup, venv, API keys, LM Studio, dev notes |
| [`README/README_MODELS.md`](README/README_MODELS.md) | Gemini benchmarks, model comparisons, testing results |
| [`README/README_PROJECT_STATUS.md`](README/README_PROJECT_STATUS.md) | DONE / TODO / Changelog / Milestones |
| [`README/README_ARCHITECTURE_DECISIONS.md`](README/README_ARCHITECTURE_DECISIONS.md) | ADRs, model selection matrices, tactical rationale |

### Integration Guides
| Document | Purpose |
|----------|---------|
| [`README/README_CloudPIISync.md`](README/README_CloudPIISync.md) | MEGA sync setup for CloudPII folder (zero-knowledge encryption) |
| [`README/README_Cloudflare_Tunnel_Windows_Setup.md`](README/README_Cloudflare_Tunnel_Windows_Setup.md) | Cloudflare Zero Trust Tunnel for Windows native Flask Web UI exposure |
| [`README/README_GOOGLE_MAPS.md`](README/README_GOOGLE_MAPS.md) | Google Maps toolkit setup (Geocoding, Directions, Places, Distance Matrix) |
| [`README/README_GOOGLE_WORKSPACE.md`](README/README_GOOGLE_WORKSPACE.md) | Gmail & Calendar OAuth setup, tool registration, token management |
| [`README/README_TTS.md`](README/README_TTS.md) | Dual TTS engines: Piper (local neural) + gTTS (cloud fallback) |
| [`README/README_WEB_UI.md`](README/README_WEB_UI.md) | Flask web dashboard — synchronous request/response, HITL, multi-LLM routing |

### Windows-MCP Integration (Windows Desktop Control)
| Document | Purpose |
|----------|---------|
| [`README/README_WindowsMCP_Setup.md`](README/README_WindowsMCP_Setup.md) | Distributed: Windows-MCP server on Windows host + Pi/Docker client |
| [`README/README_WindowsMCP_Native_Setup.md`](README/README_WindowsMCP_Native_Setup.md) | Native: Both Windows-MCP server & Personal Assistant on same Windows machine |

---

## Security & PII
- Zero PII in repo: `.gitignore` excludes `*.json`, `.env`, `toolsConfig.json`, session logs
- Workflow: See `Plan/personal_pii_security_workflow.md` for multi-device sync & backup

---

*Generated by RPI — Tactical AI Assistant to General SSB*