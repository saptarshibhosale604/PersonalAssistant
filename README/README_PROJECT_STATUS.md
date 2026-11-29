# Project Status: DONE / TODO / Changelog

> **Mission:** Living task tracker. Updated per sprint. Priority: **A > B > C**.

---

## ✅ DONE

| ID | Priority | Task | Notes |
|---|---|---|---|
| 1 | — | Mode multi-input true not working | Fixed |
| 2 | — | Remove tool calling for local LLM | Done |
| 3 | — | Start logging | Implemented |
| 4 | — | Mode context no for local LLM | Done |
| 5 | — | Remember last help options | Done |
| 6 | — | Global mode not working for webapp | Fixed |
| 7 | — | Help function not working | Fixed |
| 8 | — | Context of local LLM | Done |
| 9 | — | Streaming input from global LLM | Done |
| 10 | — | Streaming input from local LLM | Done |
| 11 | A | Refresh `.profile` auto-load with docker exec | Done |
| 12 | A | Bug: Agent second search error (`token.content_blocks[0]["text"]`) | Fixed — content_blocks index varies |
| 13 | B | Bug: List of tools ≠ number of human approvals | Fixed — `ValueError` resolved |
| 14 | B | Bug: Random `token.content_blocks[0]` missing `text` key | Fixed — added `pprint` debug |
| 15 | C | Improve: Log printing shows timestamp in console | Fixed — clean output |
| 16 | C | Improve: Log saving with timestamp + log | Done |
| 17 | C | Improve: Log saving with output | Done |
| 18 | B | Improve: Turn on/off tools in mode CLI (Tools Manager) | Done |
| 19 | A | `<leader>sts` nvim error (E141: No file name for buffer) | Workaround applied |
| 20 | B | Improve: `gp` git push | Done |
| 21 | B | Improve: `gp` add git authentication (sh script) | Done |
| 22 | B | Improve: Mode reset to default | Done |
| 23 | A | Bug: Streaming not working in local-4b with stream mode on | Fixed |
| 24 | B | Improve: `/resume <id>` to resume session/thread | Implemented — parses `Langchain/sessionResume.py`, seeds memory via shared CHECKPOINTER |

---

## 📋 TODO

| ID | Priority | Task | Details |
|---|---|---|---|
| 1 | A | Bug: Understand project & summarize in `summary.md` | Not working with `globalGemini02`; try `globalGemini01`; check `DEFAULT-MAX-TOKEN` |
| 2 | A | Bug: `toolShell` error on multiple commands | Temp fix: one cmd per user input |
| 3 | B | Improve: Plan-first mode in `agent.py` system prompt | Agent plans, waits for "execute" |
| 4 | A | Improve: Clean the code | Refactor pass needed |
| 5 | B | Improve: Change mode-vars from `true/false` to `on/off` | Consistency |
| 6 | A | Bug: Mode context `no` not working | Regression? |
| 7 | A | Bug: `qwen3.5:4b` as LLM → no output | Create minimal test case |
| 8 | B | Improve: Start next thread from userInput mode | |
| 9 | B | Bug: Sandbox not working as expected | |
| 10 | B | Bug: Gemini LLM integration not working | |
| 11 | C | Improve: Local LLM role hallucinating (JARVIS/SSB prompt) | Prompt engineering needed |
| 12 | B | Improve: Completer + mode_config_initialization | |
| 13 | B | Improve: UserContext | |
| 14 | C | Bug: `OUTPUT_FILE = f"{date_str}_output.csv"` not outputting | Filename declared in LLM-generated script |
| 15 | B | Improve: Multiple CLI instances read same mode file | Can't have one instance `llm local` + another `llm global` |
| 16 | B | Improve: Need context on file/dir name when calling `toolShell` | |
| 17 | B | TODO: Backup `finance.csv` as `<timestamp>_finance.csv.bak` | |
| 18 | B | Bug: Sandbox not working (duplicate) | |
| 19 | B | Bug: Windows logs not saved (emoji encoding) | `UnicodeDecodeError: 'charmap'` |
| 20 | A | Improve: `/plan` and `/implement` mode | Set `TOOL_INTERRUPT_POLICY = {}` to TRUE; only for specific `/plan` + model; `/plan` → save to `./Plan/`; `/implement` → save to implement file |
| 21 | A | Improve: `/os` variable | Add "You are using POWERSHELL CMD." to user input |
| 22 | B | Improve: Logs should include input/output tokens, model used | |
| 23 | C | Improve: `/exit` command | |
| 24 | B | Improve: `.env` file/system | |
| 25 | B | Bug: `input("Approved/rejected?")` — add rejected path | |
| 26 | B | Improve: Show tool args in JSON beautifier | |
| 27 | A | Bug: `/update` not working (after OS mode addition) | |
| 28 | C | Bug: `OUTPUT_FILE` format issue (duplicate) | |
| 29 | B | Improve: Skill/LLM template for git push by diff (`globalGroq01`) | |
| 30 | C | Mode config per session | |
| 31 | B | Improve: Logging — tools call per user input, per session | |
| 32 | B | Mode: input file → enter → agent processing → mode input text | |
| 33 | B | Improve: Create `E:\WORK\PROJECT\git\PersonalAssistant\Log\userInput.txt` at start | |
| 34 | B | Improve: Add "You are using POWERSHELL CMD." in tool description, not user input | |
| 35 | C | Improve: Add `REQUESTED_TOOLS_NUMBER_PER_USER_INPUT` to logging | |
| 36 | A | Improve: Add NVIDIA models (https://build.nvidia.com/settings/api-keys) | |
| 37 | C | Improve: `/new` → exit and re-run `python -m cmd` | |
| 38 | B | Bug: Gemini rate limit retry logic | If `RESOURCE_EXHAUSTED` and retry delay ≤ 30s → auto-retry |
| 39 | B | Bug: UnicodeDecodeError reading `/input` file (emoji) | `charmap` codec fails on byte 0x8f |
| 40 | — | No tool call visible for `globalNvidia01` | |
| 41 | — | Waha logger not logging outgoing messages, LLM summary | |

---

## 📅 Changelog

| Date | Version | Summary |
|---|---|---|
| 2026-10-05 | — | Gemini model benchmarks added |
| 2025-12-05 | — | Logging improvements, HITL fixes |
| 2025-11-XX | — | Multi-LLM routing, `/plan` mode, Docker deployment |

---

*Extracted from main README — Maintained by RPI Tactical AI*