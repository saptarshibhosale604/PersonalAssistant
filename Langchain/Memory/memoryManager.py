"""
Memory Manager Module

Reads user-memory.md and project-memory.md, sends the current turn (or
accumulated session turns) to a lightweight LLM for extraction of new
memorable facts, and appends them back to the files.

Design constraints:
  - Uses globalGemini02 (flash-lite) so it's fast and cheap.
  - Append-only: new facts are appended; existing content is never removed.
  - Hallucination guard: if the LLM returns output shorter than the
    existing content, the update is rejected (the LLM may have
    hallucinated a replacement instead of an addition).
"""

import os
from pathlib import Path
from typing import Optional

from Log.custom_logger import logger

# ── File paths ────────────────────────────────────────────────────────────
USER_MEMORY_PATH = os.path.join(
    "E:", os.sep, "WORK", "PROJECT", "git", "PersonalAssistant",
    "CloudPII", "UserContext", "user-memory.md",
)
PROJECT_MEMORY_PATH = os.path.join(
    "E:", os.sep, "WORK", "PROJECT", "git", "PersonalAssistant",
    "CloudPII", "UserContext", "project-memory.md",
)

# ── Max chars fed to the extraction prompt (keep cost low) ────────────────
MAX_CONTEXT_CHARS = 8000

# ── LLM extraction prompt ────────────────────────────────────────────────
_EXTRACTION_PROMPT = """\
You are a memory extraction assistant.

## Current {memory_type} memory file
```
{existing_memory}
```

## New conversation context
```
{conversation_context}
```

## Instructions
1. Read the existing memory and the new conversation context carefully.
2. Extract ONLY genuinely new, non-trivial facts about the {target_description} from the conversation context.
3. Do NOT repeat facts already present in the existing memory.
4. Do NOT remove, reorder, or rephrase any existing content.
5. Output the COMPLETE updated file: existing content first, then any new bullet points appended under the ## Facts section.
6. If there are no new facts worth remembering, output the existing file content EXACTLY as-is, with no changes.
7. Each new fact should be a single markdown bullet line starting with "- ".
"""


def _read_file(path: str) -> str:
    """Read a memory file; return empty string if missing."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return ""


def _write_file(path: str, content: str) -> None:
    """Write content to a memory file, creating parent dirs if needed."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def _build_llm():
    """Build a lightweight LLM instance (globalGemini02 / flash-lite) for extraction."""
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        max_tokens=4096,
        max_retries=2,
    )


def _extract_text(content) -> str:
    """Normalize LangChain message content (str or list of blocks) to plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                # Skip reasoning/thinking blocks if present; keep text blocks
                if block.get("type") == "thinking":
                    continue
                if "text" in block and isinstance(block["text"], str):
                    parts.append(block["text"])
            elif hasattr(block, "text") and isinstance(block.text, str):
                parts.append(block.text)
        return "\n".join(parts)
    return str(content)

def _extract_and_update(
    memory_path: str,
    memory_type: str,
    target_description: str,
    conversation_context: str,
) -> bool:
    """Run extraction for a single memory file. Returns True if file was updated."""
    existing = _read_file(memory_path)
    if not existing.strip():
        # Safety: don't create from scratch via LLM
        logger.warning(f"[MemoryManager] {memory_type} memory file is empty or missing at {memory_path}; skipping.")
        return False

    prompt = _EXTRACTION_PROMPT.format(
        memory_type=memory_type,
        existing_memory=existing,
        conversation_context=conversation_context[:MAX_CONTEXT_CHARS],
        target_description=target_description,
    )

    try:
        llm = _build_llm()
        # print(f"MemoryManager.py prompt: {prompt}")
        response = llm.invoke(prompt)
        # new_content = response.content if hasattr(response, "content") else str(response)
        raw_content = response.content if hasattr(response, "content") else str(response)
        new_content = _extract_text(raw_content).strip()

        # Strip markdown code fences the LLM might wrap the output in
        new_content = new_content.strip()
        if new_content.startswith("```"):
            # Remove opening fence line
            first_newline = new_content.index("\n")
            new_content = new_content[first_newline + 1:]
        if new_content.endswith("```"):
            new_content = new_content[:-3].rstrip()

        # ── Integrity guard ──────────────────────────────────────────
        if len(new_content.strip()) < len(existing.strip()):
            logger.warning(
                f"[MemoryManager] Hallucination guard: LLM output "
                f"({len(new_content)} chars) is shorter than existing "
                f"({len(existing)} chars). Update REJECTED for {memory_type}."
            )
            return False

        # Only write if content actually changed
        if new_content.strip() == existing.strip():
            print(f"[MemoryManager] No new facts for {memory_type}; file unchanged.")
            return False

        # Calculate the diff - what new facts were added
        existing_lines = existing.strip().split('\n')
        new_lines = new_content.strip().split('\n')
        
        # Find new lines that weren't in existing (simple approach: lines after existing content)
        # Since we append to existing, new facts are the lines beyond the original length
        added_lines = new_lines[len(existing_lines):] if len(new_lines) > len(existing_lines) else []
        
        _write_file(memory_path, new_content + "\n")
        # print(f"[MemoryManager] Updated {memory_type} memory at {memory_path}")
        
        # Log the exact new facts added
        if added_lines:
            print(f"[MemoryManager] New {memory_type} facts added:")
            for line in added_lines:
                line = line.strip()
                if line:  # Only log non-empty lines
                    print(f"  + {line}")
        else:
            # Fallback: show the tail of new content if line counting fails
            new_chars = new_content[len(existing):].strip()
            if new_chars:
                print(f"[MemoryManager] New {memory_type} data appended:")
                for line in new_chars.split('\n'):
                    line = line.strip()
                    if line:
                        print(f"  + {line}")
        
        return True

    except Exception as e:
        logger.error(f"[MemoryManager] Error updating {memory_type} memory: {e}")
        return False


# ── Public API ───────────────────────────────────────────────────────────

def update_memory(conversation_context: str) -> dict:
    """
    Run memory extraction against both user-memory and project-memory files.

    Args:
        conversation_context: The conversation text to extract from.
            For per-turn mode this is a single turn; for per-session it's
            all turns concatenated.

    Returns:
        dict with keys 'user_updated' and 'project_updated' (bool each).
    """
    if not conversation_context or not conversation_context.strip():
        return {"user_updated": False, "project_updated": False}

    print("[MemoryManager] Starting memory extraction…")

    user_ok = _extract_and_update(
        USER_MEMORY_PATH,
        memory_type="user",
        target_description="the user (preferences, habits, personal facts, goals, routines)",
        conversation_context=conversation_context,
    )

    project_ok = _extract_and_update(
        PROJECT_MEMORY_PATH,
        memory_type="project",
        target_description="the project (architecture decisions, tech stack, conventions, bugs, features)",
        conversation_context=conversation_context,
    )

    print(f"[MemoryManager] Done. user_updated={user_ok}, project_updated={project_ok}")
    return {"user_updated": user_ok, "project_updated": project_ok}
