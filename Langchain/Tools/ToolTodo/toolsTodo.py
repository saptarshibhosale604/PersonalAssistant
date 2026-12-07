"""
ToolTodo Module

Provides LangChain tools for local-first task/todo management with
JSON persistence. Supports full CRUD, tagging, priority (A/B/C/D/Z),
due dates, filtering, and predefined tag/priority validation.

Priority System (from priority.json):
- A: Immediate (deadline tomorrow)
- B: This Week (deadline start of next week)
- C: This Month (deadline start of next month)
- D: Someday (unknown/no deadline)
- Z: Notes (not a task - reference only)
"""

import json
import os
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Set
from langchain_core.tools import tool
from pathlib import Path

# ------------------------------------------------------------------ #
# Configuration - Files in ToolTodo directory
# ------------------------------------------------------------------ #
TOOL_DIR = Path(__file__).parent
TODO_FILE = TOOL_DIR / "todo.json"
TAGS_FILE = TOOL_DIR / "tags.json"
PRIORITY_FILE = TOOL_DIR / "priority.json"

VALID_STATUSES = ["pending", "in_progress", "completed", "cancelled"]

# ------------------------------------------------------------------ #
# Priority Management
# ------------------------------------------------------------------ #
def _load_priorities() -> Dict[str, Any]:
    """Load priority definitions from JSON file."""
    if not PRIORITY_FILE.exists():
        return {"priorities": [], "rules": {}}
    try:
        with open(PRIORITY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"priorities": [], "rules": {}}


def _save_priorities(data: Dict[str, Any]) -> None:
    """Atomically save priorities to JSON file."""
    temp_file = str(PRIORITY_FILE) + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(temp_file, PRIORITY_FILE)


def _get_priority_codes() -> List[str]:
    """Get list of valid priority codes (A, B, C, D, Z)."""
    priorities_data = _load_priorities()
    return [p["code"] for p in priorities_data.get("priorities", [])]


def _get_priority_info(code: str) -> Optional[Dict[str, Any]]:
    """Get full priority info by code (case-insensitive)."""
    priorities_data = _load_priorities()
    code_upper = code.upper().strip()
    for p in priorities_data.get("priorities", []):
        if p["code"].upper() == code_upper:
            return p
    return None


def _get_priority_sort_order(code: str) -> int:
    """Get sort order for priority code (lower = higher priority)."""
    info = _get_priority_info(code)
    return info.get("sort_order", 99) if info else 99


def _is_note_priority(code: str) -> bool:
    """Check if priority is Z (notes)."""
    return code.upper().strip() == "Z"


def _validate_and_normalize_priority(priority: str) -> str:
    """Validate and normalize priority code."""
    if not priority:
        return "D"  # Default to Someday
    code = priority.upper().strip()
    valid_codes = _get_priority_codes()
    if code in valid_codes:
        return code
    # Try legacy mapping
    legacy_map = {
        "CRITICAL": "A", "HIGH": "B", "MEDIUM": "C", "LOW": "D",
        "IMMEDIATE": "A", "THIS_WEEK": "B", "THIS_MONTH": "C", "SOMEDAY": "D",
        "NOTE": "Z", "NOTES": "Z"
    }
    return legacy_map.get(code, "D")


def _auto_assign_priority(due_date_str: Optional[str]) -> str:
    """
    Automatically assign priority based on due_date.
    Rules: tomorrow→A, this week→B, this month→C, else→D
    """
    if not due_date_str:
        return "D"
    
    try:
        due_dt = datetime.fromisoformat(due_date_str.replace("Z", "+00:00"))
        now = datetime.now()
        days_diff = (due_dt.date() - now.date()).days
        
        if days_diff <= 1:  # Tomorrow or today
            return "A"
        elif days_diff <= 7:  # Within a week
            return "B"
        elif days_diff <= 31:  # Within a month
            return "C"
        else:
            return "D"
    except Exception:
        return "D"


def _format_priority_display(code: str) -> str:
    """Format priority for display with icon and name."""
    info = _get_priority_info(code)
    if not info:
        return f"[?] {code}"
    icon = info.get("icon", "[?]")
    name = info.get("name", code)
    return f"{icon} {code}:{name}"


# ------------------------------------------------------------------ #
# Tag Management
# ------------------------------------------------------------------ #
def _load_tags() -> Dict[str, Any]:
    """Load predefined tags from JSON file."""
    if not TAGS_FILE.exists():
        return {"tags": [], "categories": []}
    try:
        with open(TAGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"tags": [], "categories": []}


def _save_tags(data: Dict[str, Any]) -> None:
    """Atomically save tags to JSON file."""
    temp_file = str(TAGS_FILE) + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(temp_file, TAGS_FILE)


def _get_valid_tag_names() -> Set[str]:
    """Get set of valid predefined tag names (lowercase)."""
    tags_data = _load_tags()
    return {tag["name"].lower() for tag in tags_data.get("tags", [])}


def _get_tag_info(tag_name: str) -> Optional[Dict[str, Any]]:
    """Get full tag info by name (case-insensitive)."""
    tags_data = _load_tags()
    tag_lower = tag_name.lower().strip()
    for tag in tags_data.get("tags", []):
        if tag["name"].lower() == tag_lower:
            return tag
    return None


def _validate_and_normalize_tags(tag_input: str) -> List[str]:
    """
    Parse comma-separated tags, validate against predefined tags,
    return normalized list. Unknown tags are accepted but flagged.
    """
    if not tag_input:
        return []
    
    valid_tags = _get_valid_tag_names()
    input_tags = [t.strip().lower() for t in tag_input.split(",") if t.strip()]
    
    normalized = []
    for tag in input_tags:
        matched = False
        for valid in valid_tags:
            if valid == tag:
                normalized.append(valid)
                matched = True
                break
        if not matched:
            normalized.append(tag)
    
    return normalized


def _format_tag_list(tags: List[str]) -> str:
    """Format tags with validation indicators."""
    if not tags:
        return "    Tags: (none)"
    
    valid_tags = _get_valid_tag_names()
    formatted = []
    for tag in tags:
        if tag.lower() in valid_tags:
            formatted.append(f"#{tag}")
        else:
            formatted.append(f"#{tag}?")
    return f"    Tags: {', '.join(formatted)}"


# ------------------------------------------------------------------ #
# Persistence Helpers
# ------------------------------------------------------------------ #
def _load_todos() -> Dict[str, List[Dict[str, Any]]]:
    """Load todos from JSON file. Returns dict with 'todos' key."""
    if not TODO_FILE.exists():
        return {"todos": []}
    try:
        with open(TODO_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return {"todos": data}
            return data if "todos" in data else {"todos": []}
    except Exception:
        return {"todos": []}


def _save_todos(data: Dict[str, List[Dict[str, Any]]]) -> None:
    """Atomically save todos to JSON file."""
    temp_file = str(TODO_FILE) + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(temp_file, TODO_FILE)


def _generate_id() -> str:
    """Generate a short unique ID."""
    return f"todo_{uuid.uuid4().hex[:8]}"


def _validate_status(status: str) -> str:
    """Validate and normalize status."""
    s = status.lower().strip()
    if s not in VALID_STATUSES:
        return "pending"
    return s


def _parse_datetime(dt_str: Optional[str]) -> Optional[str]:
    """Parse various datetime formats to ISO format."""
    if not dt_str:
        return None
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%d-%m-%Y %H:%M:%S",
        "%d-%m-%Y %H:%M",
        "%d-%m-%Y",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(dt_str, fmt).isoformat()
        except ValueError:
            continue
    try:
        datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt_str
    except ValueError:
        pass
    return None


def _format_todo(todo: Dict[str, Any], verbose: bool = False) -> str:
    """Format a single todo for display."""
    status_icon = {
        "pending": "[ ]",
        "in_progress": "[~]",
        "completed": "[X]",
        "cancelled": "[-]"
    }.get(todo.get("status", "pending"), "[ ]")
    
    priority_code = todo.get("priority", "D")
    priority_display = _format_priority_display(priority_code)
    
    lines = [
        f"{status_icon} [{todo['id']}] {priority_display} {todo['title']}"
    ]
    
    if verbose:
        if todo.get("description"):
            lines.append(f"    Description: {todo['description']}")
        lines.append(_format_tag_list(todo.get("tags", [])))
        if todo.get("due_date"):
            lines.append(f"    Due: {todo['due_date']}")
        lines.append(f"    Status: {todo['status']} | Priority: {priority_code}")
        lines.append(f"    Created: {todo['created_at']} | Updated: {todo['updated_at']}")
    
    return "\n".join(lines)


# ------------------------------------------------------------------ #
# LangChain Tools - Todo CRUD
# ------------------------------------------------------------------ #

@tool
def create_todo(
    title: str,
    description: str = "",
    priority: str = "",
    due_date: str = "",
    tags: str = ""
) -> str:
    """
    Create a new todo task or note with tag/priority validation.
    
    Args:
        title: Brief title of the task or note (required).
        description: Detailed description. For notes (priority Z), this holds the note content.
        priority: Priority code - A (Immediate/tomorrow), B (This Week), C (This Month), 
                  D (Someday/unknown), Z (Notes/reference only). 
                  If empty, auto-assigned from due_date: tomorrow→A, this week→B, this month→C, else→D.
        due_date: Due date in YYYY-MM-DD or YYYY-MM-DD HH:MM format. Used for auto-priority.
        tags: Comma-separated tags (e.g., "mission,critical,backend"). 
              Validated against predefined tags in tags.json.
    
    Notes:
        - Priority Z creates a NOTE (not a task) - excluded from standard task lists.
        - Notes are for reference: meeting notes, ideas, documentation snippets.
        - Use priority Z with description for note content, title for note subject.
    """
    try:
        data = _load_todos()
        todos = data.get("todos", [])
        
        now = datetime.now().isoformat()
        todo_id = _generate_id()
        
        # Parse and validate tags
        tag_list = _validate_and_normalize_tags(tags)
        
        # Parse due date
        parsed_due = _parse_datetime(due_date) if due_date else None
        
        # Determine priority
        if priority:
            priority_code = _validate_and_normalize_priority(priority)
        else:
            priority_code = _auto_assign_priority(parsed_due)
        
        is_note = _is_note_priority(priority_code)
        
        new_todo = {
            "id": todo_id,
            "title": title.strip(),
            "description": description.strip(),
            "priority": priority_code,
            "status": "pending" if not is_note else "note",
            "tags": tag_list,
            "due_date": parsed_due,
            "created_at": now,
            "updated_at": now,
            "completed_at": None
        }
        
        todos.append(new_todo)
        data["todos"] = todos
        _save_todos(data)
        
        # Check for unknown tags
        valid_tags = _get_valid_tag_names()
        unknown = [t for t in tag_list if t.lower() not in valid_tags]
        warning = ""
        if unknown:
            warning = f"\n[WARNING] Unknown tags (not in predefined list): {', '.join(unknown)}"
        
        type_label = "NOTE" if is_note else "TODO"
        return f"[SUCCESS] {type_label} created!{warning}\n{_format_todo(new_todo, verbose=True)}"
    except Exception as e:
        return f"[ERROR] Failed to create todo: {str(e)}"


@tool
def list_todos(
    status: str = "",
    priority: str = "",
    tag: str = "",
    show_completed: bool = False,
    show_notes: bool = False,
    limit: int = 50
) -> str:
    """
    List todos with optional filters.
    
    Args:
        status: Filter by status - pending, in_progress, completed, cancelled, note.
        priority: Filter by priority - A, B, C, D, Z.
        tag: Filter by tag (partial match, case-insensitive).
        show_completed: Include completed/cancelled todos (default: false).
        show_notes: Include priority Z notes (default: false).
        limit: Maximum number of items to return (default: 50).
    """
    try:
        data = _load_todos()
        todos = data.get("todos", [])
        
        # Apply filters
        filtered = todos
        
        if status:
            filtered = [t for t in filtered if t.get("status", "").lower() == status.lower()]
        
        if priority:
            filtered = [t for t in filtered if t.get("priority", "").upper() == priority.upper()]
        
        if tag:
            tag_lower = tag.lower()
            filtered = [t for t in filtered if any(tag_lower in tg.lower() for tg in t.get("tags", []))]
        
        if not show_completed:
            filtered = [t for t in filtered if t.get("status") not in ("completed", "cancelled")]
        
        # Only filter out notes if not explicitly requesting them via priority=Z or show_notes=True
        explicit_note_request = (priority and priority.upper() == "Z") or show_notes
        if not explicit_note_request:
            filtered = [t for t in filtered if not _is_note_priority(t.get("priority", ""))]
        
        # Sort: by priority sort_order, then by due date, then by created
        filtered.sort(key=lambda t: (
            _get_priority_sort_order(t.get("priority", "D")),
            t.get("due_date") or "zzzzzzzz",
            t.get("created_at", "")
        ))
        
        # Limit results
        filtered = filtered[:limit]
        
        if not filtered:
            return "No items found matching criteria."
        
        # Count notes vs tasks
        notes_count = sum(1 for t in filtered if _is_note_priority(t.get("priority", "")))
        tasks_count = len(filtered) - notes_count
        
        output = f"=== List ({tasks_count} tasks"
        if notes_count:
            output += f", {notes_count} notes"
        output += f") ===\n"
        output += "=" * 50 + "\n"
        for todo in filtered:
            output += _format_todo(todo) + "\n"
        
        return output
    except Exception as e:
        return f"[ERROR] Failed to list todos: {str(e)}"


@tool
def get_todo(todo_id: str) -> str:
    """
    Get detailed view of a single todo or note by ID.
    
    Args:
        todo_id: The ID (e.g., todo_a1b2c3d4).
    """
    try:
        data = _load_todos()
        todos = data.get("todos", [])
        
        todo = next((t for t in todos if t["id"] == todo_id), None)
        if not todo:
            return f"[ERROR] Item with ID '{todo_id}' not found."
        
        return _format_todo(todo, verbose=True)
    except Exception as e:
        return f"[ERROR] Failed to get item: {str(e)}"


@tool
def update_todo(
    todo_id: str,
    title: str = "",
    description: str = "",
    priority: str = "",
    status: str = "",
    due_date: str = "",
    tags: str = ""
) -> str:
    """
    Update an existing todo or note. Only provided fields are changed.
    Tags and priority validated against predefined lists.
    
    Args:
        todo_id: The ID to update (required).
        title: New title.
        description: New description.
        priority: New priority - A, B, C, D, Z.
        status: New status - pending, in_progress, completed, cancelled, note.
        due_date: New due date in YYYY-MM-DD or YYYY-MM-DD HH:MM format.
        tags: New comma-separated tags (replaces existing, validated).
    """
    try:
        data = _load_todos()
        todos = data.get("todos", [])
        
        idx = next((i for i, t in enumerate(todos) if t["id"] == todo_id), None)
        if idx is None:
            return f"[ERROR] Item with ID '{todo_id}' not found."
        
        todo = todos[idx]
        changed = []
        
        if title:
            todo["title"] = title.strip()
            changed.append("title")
        if description:
            todo["description"] = description.strip()
            changed.append("description")
        if priority:
            new_priority = _validate_and_normalize_priority(priority)
            todo["priority"] = new_priority
            # Auto-update status for notes
            if _is_note_priority(new_priority):
                todo["status"] = "note"
            elif todo["status"] == "note":
                todo["status"] = "pending"
            changed.append("priority")
        if status:
            new_status = _validate_status(status)
            # Prevent setting note status on non-Z priority
            if new_status == "note" and not _is_note_priority(todo.get("priority", "")):
                return "[ERROR] Cannot set status='note' on non-Z priority. Set priority='Z' first."
            todo["status"] = new_status
            if new_status == "completed" and todo["status"] != "completed":
                todo["completed_at"] = datetime.now().isoformat()
            elif todo["status"] == "completed" and new_status != "completed":
                todo["completed_at"] = None
            changed.append("status")
        if due_date:
            parsed = _parse_datetime(due_date)
            if parsed is None and due_date.strip():
                return f"[ERROR] Invalid due_date format: '{due_date}'. Use YYYY-MM-DD or YYYY-MM-DD HH:MM."
            todo["due_date"] = parsed
            changed.append("due_date")
        if tags is not None:
            new_tags = _validate_and_normalize_tags(tags)
            todo["tags"] = new_tags
            changed.append("tags")
        
        if changed:
            todo["updated_at"] = datetime.now().isoformat()
            todos[idx] = todo
            data["todos"] = todos
            _save_todos(data)
            
            valid_tags = _get_valid_tag_names()
            unknown = [t for t in todo["tags"] if t.lower() not in valid_tags]
            warning = ""
            if unknown:
                warning = f"\n[WARNING] Unknown tags: {', '.join(unknown)}"
            
            return f"[SUCCESS] Item updated ({', '.join(changed)}){warning}\n{_format_todo(todo, verbose=True)}"
        else:
            return f"[INFO] No changes provided. Item unchanged.\n{_format_todo(todo, verbose=True)}"
    except Exception as e:
        return f"[ERROR] Failed to update item: {str(e)}"


@tool
def delete_todo(todo_id: str, confirm: bool = False) -> str:
    """
    Delete a todo or note by ID.
    
    Args:
        todo_id: The ID to delete (required).
        confirm: Must be true to actually delete (safety).
    """
    try:
        if not confirm:
            return "[ERROR] Deletion requires confirm=true for safety."
        
        data = _load_todos()
        todos = data.get("todos", [])
        
        idx = next((i for i, t in enumerate(todos) if t["id"] == todo_id), None)
        if idx is None:
            return f"[ERROR] Item with ID '{todo_id}' not found."
        
        deleted = todos.pop(idx)
        data["todos"] = todos
        _save_todos(data)
        
        type_label = "NOTE" if _is_note_priority(deleted.get("priority", "")) else "TODO"
        return f"[SUCCESS] {type_label} deleted: [{deleted['id']}] {deleted['title']}"
    except Exception as e:
        return f"[ERROR] Failed to delete item: {str(e)}"


@tool
def complete_todo(todo_id: str) -> str:
    """
    Mark a todo as completed. Does not work on notes (priority Z).
    
    Args:
        todo_id: The ID to complete (required).
    """
    from Langchain.Tools.ToolTodo.toolsTodo import update_todo as update_func
    return update_func.invoke({"todo_id": todo_id, "status": "completed"})


@tool
def reopen_todo(todo_id: str) -> str:
    """
    Reopen a completed/cancelled todo (set status to pending).
    
    Args:
        todo_id: The ID to reopen (required).
    """
    from Langchain.Tools.ToolTodo.toolsTodo import update_todo as update_func
    return update_func.invoke({"todo_id": todo_id, "status": "pending"})


@tool
def todo_stats() -> str:
    """
    Get statistics about all todos (excludes notes by default).
    """
    try:
        data = _load_todos()
        todos = data.get("todos", [])
        
        if not todos:
            return "=== Statistics ===\nNo items recorded."
        
        # Separate notes and tasks
        notes = [t for t in todos if _is_note_priority(t.get("priority", ""))]
        tasks = [t for t in todos if not _is_note_priority(t.get("priority", ""))]
        
        total_tasks = len(tasks)
        total_notes = len(notes)
        
        if total_tasks == 0 and total_notes == 0:
            return "=== Statistics ===\nNo items recorded."
        
        by_status = {}
        by_priority = {}
        by_tag = {}
        overdue = 0
        now = datetime.now()
        
        for todo in tasks:  # Only count tasks for stats
            status = todo.get("status", "pending")
            by_status[status] = by_status.get(status, 0) + 1
            
            priority = todo.get("priority", "D")
            by_priority[priority] = by_priority.get(priority, 0) + 1
            
            for tag in todo.get("tags", []):
                by_tag[tag] = by_tag.get(tag, 0) + 1
            
            due = todo.get("due_date")
            if due and status not in ("completed", "cancelled"):
                try:
                    due_dt = datetime.fromisoformat(due.replace("Z", "+00:00"))
                    if due_dt < now:
                        overdue += 1
                except Exception:
                    pass
        
        output = "=== Statistics ===\n"
        output += "=" * 40 + "\n"
        output += f"Tasks: {total_tasks} | Notes: {total_notes}\n\n"
        
        if total_tasks > 0:
            output += "By Status (tasks only):\n"
            for s in VALID_STATUSES:
                count = by_status.get(s, 0)
                if count > 0:
                    output += f"  {s}: {count}\n"
            
            output += "\nBy Priority (tasks only):\n"
            priority_codes = _get_priority_codes()
            for p in priority_codes:
                if p == "Z":
                    continue
                count = by_priority.get(p, 0)
                if count > 0:
                    info = _get_priority_info(p)
                    name = info.get("name", p) if info else p
                    output += f"  {p} ({name}): {count}\n"
            
            if by_tag:
                output += "\nTop Tags:\n"
                for tag, count in sorted(by_tag.items(), key=lambda x: -x[1])[:10]:
                    output += f"  #{tag}: {count}\n"
            
            if overdue:
                output += f"\n⚠️ Overdue: {overdue}\n"
        
        if total_notes > 0:
            output += f"\nNotes: {total_notes} (excluded from task stats)\n"
        
        return output
    except Exception as e:
        return f"[ERROR] Failed to get stats: {str(e)}"


@tool
def clear_completed(confirm: bool = False) -> str:
    """
    Remove all completed and cancelled todos (keeps notes).
    
    Args:
        confirm: Must be true to actually clear (safety).
    """
    try:
        if not confirm:
            return "[ERROR] Clearing requires confirm=true for safety."
        
        data = _load_todos()
        todos = data.get("todos", [])
        
        original_count = len(todos)
        todos = [t for t in todos if t.get("status") not in ("completed", "cancelled")]
        removed = original_count - len(todos)
        
        data["todos"] = todos
        _save_todos(data)
        
        return f"[SUCCESS] Cleared {removed} completed/cancelled items. {len(todos)} remaining."
    except Exception as e:
        return f"[ERROR] Failed to clear completed: {str(e)}"


# ------------------------------------------------------------------ #
# LangChain Tools - Tag Management
# ------------------------------------------------------------------ #

@tool
def list_tags(category: str = "") -> str:
    """
    List all predefined tags from tags.json.
    
    Args:
        category: Optional filter by category (operations, priority, development, etc.)
    """
    try:
        tags_data = _load_tags()
        tags = tags_data.get("tags", [])
        categories = tags_data.get("categories", [])
        
        if category:
            tags = [t for t in tags if t.get("category", "").lower() == category.lower()]
        
        if not tags:
            return f"No tags found{f' in category: {category}' if category else ''}."
        
        output = f"=== Predefined Tags ({len(tags)} items) ===\n"
        if category:
            output += f"Category filter: {category}\n"
        output += "=" * 50 + "\n"
        
        by_category = {}
        for tag in tags:
            cat = tag.get("category", "uncategorized")
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(tag)
        
        for cat in sorted(by_category.keys()):
            output += f"\n[{cat.upper()}]\n"
            for tag in sorted(by_category[cat], key=lambda x: x["name"]):
                color = tag.get("color", "")
                desc = tag.get("description", "")
                output += f"  #{tag['name']} - {desc}"
                if color:
                    output += f" (color: {color})"
                output += "\n"
        
        output += f"\n\nAvailable Categories: {', '.join(sorted(categories))}"
        return output
    except Exception as e:
        return f"[ERROR] Failed to list tags: {str(e)}"


@tool
def add_tag(
    name: str,
    description: str = "",
    color: str = "",
    category: str = "custom"
) -> str:
    """
    Add a new predefined tag to tags.json.
    
    Args:
        name: Tag name (lowercase, no spaces, e.g., "new-feature").
        description: What this tag represents.
        color: Optional color hint (red, orange, yellow, green, blue, purple, cyan, gray, pink).
        category: Category (operations, priority, development, maintenance, planning, communication, personal, status, schedule, improvement, custom).
    """
    try:
        tags_data = _load_tags()
        tags = tags_data.get("tags", [])
        categories = set(tags_data.get("categories", []))
        
        name = name.lower().strip().replace(" ", "-")
        if not name:
            return "[ERROR] Tag name cannot be empty."
        
        if any(t["name"].lower() == name for t in tags):
            return f"[ERROR] Tag '{name}' already exists."
        
        valid_categories = [
            "operations", "priority", "development", "maintenance", 
            "planning", "communication", "personal", "status", 
            "schedule", "improvement", "custom"
        ]
        if category not in valid_categories:
            category = "custom"
        
        categories.add(category)
        
        new_tag = {
            "name": name,
            "description": description.strip(),
            "color": color.lower().strip() if color else "",
            "category": category
        }
        
        tags.append(new_tag)
        tags_data["tags"] = tags
        tags_data["categories"] = sorted(list(categories))
        _save_tags(tags_data)
        
        return f"[SUCCESS] Tag added: #{name} ({category})"
    except Exception as e:
        return f"[ERROR] Failed to add tag: {str(e)}"


@tool
def remove_tag(name: str, confirm: bool = False) -> str:
    """
    Remove a predefined tag from tags.json.
    
    Args:
        name: Tag name to remove.
        confirm: Must be true to actually remove (safety).
    """
    try:
        if not confirm:
            return "[ERROR] Removal requires confirm=true for safety."
        
        tags_data = _load_tags()
        tags = tags_data.get("tags", [])
        
        name_lower = name.lower().strip()
        idx = next((i for i, t in enumerate(tags) if t["name"].lower() == name_lower), None)
        if idx is None:
            return f"[ERROR] Tag '{name}' not found."
        
        removed = tags.pop(idx)
        tags_data["tags"] = tags
        _save_tags(tags_data)
        
        return f"[SUCCESS] Tag removed: #{removed['name']}"
    except Exception as e:
        return f"[ERROR] Failed to remove tag: {str(e)}"


@tool
def suggest_tags(title: str, description: str = "", limit: int = 5) -> str:
    """
    Suggest relevant predefined tags based on todo title/description.
    
    Args:
        title: Todo title.
        description: Todo description.
        limit: Maximum suggestions to return.
    """
    try:
        tags_data = _load_tags()
        tags = tags_data.get("tags", [])
        
        text = f"{title} {description}".lower()
        words = set(text.split())
        
        scored = []
        for tag in tags:
            score = 0
            tag_name = tag["name"].lower()
            tag_desc = tag.get("description", "").lower()
            
            if tag_name in text:
                score += 10
            if any(w in tag_name for w in words):
                score += 5
            if any(w in tag_desc for w in words):
                score += 3
            if tag.get("category") == "priority" and any(w in text for w in ["urgent", "asap", "critical", "important"]):
                score += 5
            
            if score > 0:
                scored.append((score, tag))
        
        scored.sort(key=lambda x: -x[0])
        suggestions = scored[:limit]
        
        if not suggestions:
            return "No tag suggestions found. Use list_tags to see all available tags."
        
        output = f"=== Tag Suggestions ({len(suggestions)}) ===\n"
        for score, tag in suggestions:
            output += f"  #{tag['name']} ({tag['category']}) - {tag['description']} [score: {score}]\n"
        
        return output
    except Exception as e:
        return f"[ERROR] Failed to suggest tags: {str(e)}"


# ------------------------------------------------------------------ #
# LangChain Tools - Priority Management
# ------------------------------------------------------------------ #

@tool
def list_priorities() -> str:
    """
    List all priority definitions from priority.json with rules and guidance.
    """
    try:
        priorities_data = _load_priorities()
        priorities = priorities_data.get("priorities", [])
        rules = priorities_data.get("rules", {})
        
        if not priorities:
            return "No priorities defined."
        
        output = "=== Priority System ===\n"
        output += "=" * 50 + "\n\n"
        
        for p in sorted(priorities, key=lambda x: x.get("sort_order", 99)):
            code = p.get("code", "?")
            name = p.get("name", "")
            desc = p.get("description", "")
            deadline = p.get("deadline_rule", "")
            urgency = p.get("urgency", "")
            color = p.get("color", "")
            icon = p.get("icon", "")
            guidance = p.get("guidance", "")
            
            output += f"{icon} {code} - {name}\n"
            output += f"    {desc}\n"
            output += f"    Deadline Rule: {deadline} | Urgency: {urgency}"
            if color:
                output += f" | Color: {color}"
            output += "\n"
            output += f"    Guidance: {guidance}\n\n"
        
        # Show rules
        if rules:
            output += "=== Rules ===\n"
            for rule_name, rule_info in rules.items():
                if isinstance(rule_info, dict):
                    enabled = rule_info.get("enabled", False)
                    desc = rule_info.get("description", "")
                    output += f"  {rule_name}: {'ENABLED' if enabled else 'DISABLED'} - {desc}\n"
        
        # Usage examples
        examples = priorities_data.get("usage_examples", [])
        if examples:
            output += "\n=== Usage Examples ===\n"
            for ex in examples:
                output += f"  {ex}\n"
        
        return output
    except Exception as e:
        return f"[ERROR] Failed to list priorities: {str(e)}"


@tool
def suggest_priority(due_date: str = "", title: str = "", description: str = "") -> str:
    """
    Suggest priority based on due_date and content keywords.
    
    Args:
        due_date: Due date in YYYY-MM-DD format (primary factor).
        title: Task title (for keyword analysis).
        description: Task description (for keyword analysis).
    """
    try:
        # Primary: due_date based
        parsed_due = _parse_datetime(due_date) if due_date else None
        auto_priority = _auto_assign_priority(parsed_due)
        
        # Secondary: keyword analysis
        text = f"{title} {description}".lower()
        keyword_boost = ""
        
        urgent_words = ["urgent", "asap", "critical", "emergency", "production", "down", "outage", "blocker"]
        week_words = ["this week", "weekly", "sprint", "deliverable", "review", "meeting"]
        month_words = ["this month", "monthly", "quarterly", "goal", "objective", "learning", "research"]
        
        if any(w in text for w in urgent_words):
            keyword_boost = " (keywords suggest A)"
        elif any(w in text for w in week_words):
            keyword_boost = " (keywords suggest B)"
        elif any(w in text for w in month_words):
            keyword_boost = " (keywords suggest C)"
        
        info = _get_priority_info(auto_priority)
        name = info.get("name", "") if info else ""
        icon = info.get("icon", "") if info else ""
        guidance = info.get("guidance", "") if info else ""
        
        output = f"=== Priority Suggestion ===\n"
        output += f"Suggested: {icon} {auto_priority} - {name}{keyword_boost}\n"
        output += f"Guidance: {guidance}\n"
        
        if parsed_due:
            output += f"Based on due_date: {due_date}\n"
        else:
            output += "No due_date provided -> defaulted to D (Someday)\n"
        
        return output
    except Exception as e:
        return f"[ERROR] Failed to suggest priority: {str(e)}"


# ------------------------------------------------------------------ #
# Tool Registry
# ------------------------------------------------------------------ #
toolsBasic = [
    create_todo,
    list_todos,
    get_todo,
    update_todo,
    delete_todo,
    complete_todo,
    reopen_todo,
    todo_stats,
    clear_completed,
    # Tag management
    list_tags,
    add_tag,
    remove_tag,
    suggest_tags,
    # Priority management
    list_priorities,
    suggest_priority,
]

# Export all tools including list_priorities
tools = toolsBasic


def ToolsList() -> List[Any]:
    """Return the list of tools provided by this module."""
    global tools
    return tools