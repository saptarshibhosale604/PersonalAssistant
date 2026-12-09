"""
Turn Logger Module (JSON Format)

Provides structured per-turn logging with token statistics, tool calls,
and agent output. Serializes the entire session into a clean JSON structure
at ./Log/SessionLog/session_[ID]_[TIMESTAMP].json
"""

import time
import json
import logging
import os
import threading
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone

from Log import custom_logger

# Module-level state for the current turn and session turns list
_current_turn: Optional['TurnRecord'] = None
_session_turns: List[Dict[str, Any]] = []
_turn_lock = threading.Lock()

MAX_TOOL_RESULT_LENGTH = 2000  # Truncate long tool results in log


@dataclass
class TurnRecord:
    """Holds all data for a single user turn."""
    count: int
    user_input: str
    started_at: float
    source: str = "unknown"  # Origin: "cli", "web_ui", "whatsapp", "api", "test", "unknown"
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    tool_messages: List[Dict[str, Any]] = field(default_factory=list)
    agent_output: str = ''
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    duration_s: Optional[float] = None
    model_name: str = ''
    error: Optional[str] = None
    input_cost: float = 0.0
    output_cost: float = 0.0
    total_cost: float = 0.0

    def add_tool_call(self, name: str, args: Dict[str, Any]) -> None:
        """Add a tool call to the record."""
        self.tool_calls.append({"name": name, "args": args})

    def add_tool_message(self, name: str, result: Any) -> None:
        """Add a tool message/result to the record."""
        result_str = str(result)
        self.tool_messages.append({"name": name, "result": result_str})

    def add_usage(self, input_tokens: Optional[int], output_tokens: Optional[int],
                  total_tokens: Optional[int], duration_s: Optional[float],
                  model_name: str) -> None:
        """Accumulate token usage across multiple LLM calls in a turn."""
        if input_tokens is not None:
            self.input_tokens = (self.input_tokens or 0) + input_tokens
        if output_tokens is not None:
            self.output_tokens = (self.output_tokens or 0) + output_tokens
        if total_tokens is not None:
            self.total_tokens = (self.total_tokens or 0) + total_tokens
        elif input_tokens is not None and output_tokens is not None:
            self.total_tokens = (self.total_tokens or 0) + input_tokens + output_tokens
        
        if duration_s is not None:
            self.duration_s = (self.duration_s or 0.0) + duration_s
        
        if model_name and not self.model_name:
            self.model_name = model_name
        
        # Calculate and accumulate cost
        if input_tokens is not None and output_tokens is not None and model_name:
            try:
                from Langchain.pricing import calculate_cost_by_model
                cost_info = calculate_cost_by_model(input_tokens, output_tokens, model_name)
                self.input_cost += cost_info["input_cost"]
                self.output_cost += cost_info["output_cost"]
                self.total_cost += cost_info["total_cost"]
            except Exception:
                # Silently ignore pricing errors
                pass

    def set_agent_output(self, text: str) -> None:
        """Set the agent's final output text."""
        self.agent_output = text

    def set_error(self, error: str) -> None:
        """Mark the turn as having an error."""
        self.error = error


def _truncate(text: str, max_len: int = MAX_TOOL_RESULT_LENGTH) -> str:
    """Truncate text with a marker if it exceeds max_len."""
    if len(text) <= max_len:
        return text
    truncated = len(text) - max_len
    return text[:max_len] + f"\n[truncated {truncated} chars]"


def _format_tokens_per_second(output_tokens: Optional[int], duration_s: Optional[float]) -> float:
    """Calculate tokens per second."""
    if output_tokens is None or duration_s is None or duration_s <= 0:
        return 0.0
    return round(output_tokens / duration_s, 2)


def _flush_session_to_disk() -> None:
    """Write the complete session object to the JSON log file and a corresponding Markdown file."""
    try:
        # Use the dedicated JSON log path from custom_logger
        json_path = getattr(custom_logger, 'json_log_path', None)
        if not json_path:
            # Fallback: derive from log_path
            json_path = os.path.splitext(custom_logger.log_path)[0] + ".json"
        
        # DEBUG
        print(f"[TURN_LOGGER] log_path={custom_logger.log_path}", flush=True)
        # print(f"[TURN_LOGGER] json_log_path={getattr(custom_logger, 'json_log_path', 'NOT SET')}", flush=True)
        print(f"[TURN_LOGGER] json_path={json_path}", flush=True)
        
        session_data = {
            "session_meta": {
                "log_file": os.path.basename(custom_logger.log_path),
                "json_file": os.path.basename(json_path),
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
            "turns": _session_turns
        }
        # 1. Write JSON log
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(session_data, f, indent=2, ensure_ascii=False)

        # 2. Write Markdown log sidecar (.md)
        md_path = os.path.splitext(json_path)[0] + ".md"
        md_lines = [
            f"# Session Log: {os.path.basename(custom_logger.log_path)}",
            f"",
            f"- **Created At (UTC):** {session_data['session_meta']['created_at']}",
            f"- **Total Turns:** {len(_session_turns)}",
            f"",
            f"---",
            f""
        ]

        for turn in _session_turns:
            md_lines.append(f"## Turn {turn['turn_id']}")
            md_lines.append(f"**Timestamp:** `{turn['timestamp']}`  ")
            md_lines.append(f"**Source:** `{turn.get('source', 'cli')}`  ")
            md_lines.append(f"**Model:** `{turn['metrics']['model_name']}` | **Duration:** `{turn['metrics']['duration_seconds']}s` | **Tokens:** In `{turn['metrics']['input_tokens']}` / Out `{turn['metrics']['output_tokens']}` (Total: `{turn['metrics']['total_tokens']}`) | **Cost:** `${turn['metrics'].get('total_cost_usd', 0):.6f}`")
            md_lines.append(f"")
            md_lines.append(f"### User Input")
            # md_lines.append(f"```text")
            md_lines.append(turn['user_input'])
            # md_lines.append(f"```")
            md_lines.append(f"")

            if turn['tool_calls']:
                md_lines.append(f"### Tool Calls")
                for tc in turn['tool_calls']:
                    md_lines.append(f"- **`{tc['name']}`**")
                    md_lines.append(f"  - Args: `{json.dumps(tc['args'], ensure_ascii=False)}`")
                md_lines.append(f"")

            if turn['tool_messages']:
                md_lines.append(f"### Tool Messages / Results")
                for tm in turn['tool_messages']:
                    md_lines.append(f"- **`{tm['name']}`**")
                    md_lines.append(f"  ```text")
                    md_lines.append(f"{tm['result']}")
                    md_lines.append(f"  ```")
                md_lines.append(f"")

            md_lines.append(f"### Agent Output")
            # md_lines.append(f"```text")
            md_lines.append(turn['agent_output'])
            # md_lines.append(f"```")
            md_lines.append(f"")

            if turn['error']:
                md_lines.append(f"> **Error:** `{turn['error']}`")
                md_lines.append(f"")

            md_lines.append(f"---")
            md_lines.append(f"")

        with open(md_path, "w", encoding="utf-8") as f_md:
            f_md.write("\n".join(md_lines))

    except Exception as e:
        print(f"[TurnLogger] Failed to write session JSON/MD logs: {e}")


def begin_turn(count: int, user_input: str, source: str = "unknown") -> TurnRecord:
    """Start a new turn record."""
    global _current_turn
    with _turn_lock:
        _current_turn = TurnRecord(
            count=count,
            user_input=user_input,
            started_at=time.perf_counter(),
            source=source
        )
    return _current_turn


def get_current_turn() -> Optional[TurnRecord]:
    """Get the currently active turn record, if any."""
    return _current_turn


def add_tool_call(name: str, args: Dict[str, Any]) -> None:
    """Add a tool call to the current turn."""
    turn = get_current_turn()
    if turn:
        turn.add_tool_call(name, args)


def add_tool_message(name: str, result: Any) -> None:
    """Add a tool message/result to the current turn."""
    turn = get_current_turn()
    if turn:
        turn.add_tool_message(name, result)


def add_usage(input_tokens: Optional[int], output_tokens: Optional[int],
              total_tokens: Optional[int], duration_s: Optional[float],
              model_name: str) -> None:
    """Add token usage metrics to the current turn."""
    turn = get_current_turn()
    if turn:
        turn.add_usage(input_tokens, output_tokens, total_tokens, duration_s, model_name)


def reset_session_turns() -> None:
    """Clear all session turns in memory when starting a new session."""
    global _session_turns, _current_turn
    with _turn_lock:
        _session_turns = []
        _current_turn = None


def set_agent_output(text: str) -> None:
    """Set the agent output for the current turn."""
    turn = get_current_turn()
    if turn:
        turn.set_agent_output(text)


def end_turn() -> Optional[Dict[str, Any]]:
    """
    Finalize the current turn, append to session turns, flush JSON to disk, and clear.
    """
    global _current_turn
    
    with _turn_lock:
        turn = _current_turn
        if not turn:
            return None
        
        if turn.duration_s is None:
            turn.duration_s = time.perf_counter() - turn.started_at
        
        # Prepare truncated tool messages for JSON storage
        processed_tool_messages = [
            {"name": tm["name"], "result": _truncate(tm["result"])}
            for tm in turn.tool_messages
        ]
        
        turn_dict = {
            "turn_id": turn.count,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "source": turn.source,
            "user_input": turn.user_input,
            "tool_calls": turn.tool_calls,
            "tool_messages": processed_tool_messages,
            "agent_output": turn.agent_output if turn.agent_output else "(No output or command handled)",
            "metrics": {
                "model_name": turn.model_name or "n/a",
                "input_tokens": turn.input_tokens,
                "output_tokens": turn.output_tokens,
                "total_tokens": turn.total_tokens,
                "tokens_per_second": _format_tokens_per_second(turn.output_tokens, turn.duration_s),
                "duration_seconds": round(turn.duration_s, 2) if turn.duration_s else 0.0,
                "input_cost_usd": round(turn.input_cost, 6),
                "output_cost_usd": round(turn.output_cost, 6),
                "total_cost_usd": round(turn.total_cost, 6),
            },
            "error": turn.error
        }
        
        _session_turns.append(turn_dict)
        _flush_session_to_disk()
        
        _current_turn = None
        return turn_dict


def set_json_sidecar_enabled(enabled: bool) -> None:
    """Legacy helper for backward compatibility."""
    pass


def get_session_turns() -> List[Dict[str, Any]]:
    """Return a copy of all recorded session turns.

    Used by the memory manager in per-session mode to build a bulk
    conversation context from every turn in the current session.
    """
    with _turn_lock:
        return list(_session_turns)

