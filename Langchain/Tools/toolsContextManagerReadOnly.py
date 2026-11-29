"""
Tools Read Context Manager Module

This module provides two tools:
1. ReadProjectContext: Reads and returns project context from README.md and CloudPII/UserContext/project-memory.md.
2. ReadUserContext: Reads and returns user context from CloudPII/UserContext/user-memory.md.

Author: Assistant
Created: October 2025
"""

import os
from langchain.tools import tool
from Log.log_utils import PrintFunctionName


@tool("ReadProjectContext", description="Read project overview from README.md and project-memory.md to get project architecture, technology stack, structure, and active status.")
@PrintFunctionName
def ReadProjectContext() -> str:
    """
    Read and return the content of README.md and CloudPII/UserContext/project-memory.md.

    Returns:
        str: Combined content of project context files or error message if not found.
    """
    project_files = [
        ("README.md", ["README.md", "./README.md", "../README.md", "../../README.md"]),
        ("CloudPII/UserContext/project-memory.md", [
            r"CloudPII\UserContext\project-memory.md",
            r"./CloudPII\UserContext\project-memory.md",
            r"../CloudPII\UserContext\project-memory.md",
            "CloudPII/UserContext/project-memory.md",
            "./CloudPII/UserContext/project-memory.md"
        ])
    ]

    content_parts = []
    
    for label, paths in project_files:
        found = False
        for path in paths:
            if os.path.exists(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        text = f.read()
                        content_parts.append(f"=== {label} ===\n{text}")
                        print(f"[OK] Successfully read {label} from {path}")
                        found = True
                        break
                except Exception as e:
                    content_parts.append(f"=== {label} ===\nError reading at {path}: {str(e)}")
                    found = True
                    break
        if not found:
            content_parts.append(f"=== {label} ===\nError: {label} file not found.")

    return "\n\n".join(content_parts)


@tool("ReadUserContext", description="Read CloudPII\\UserContext\\user-memory.md to get user profile, preferences, and background information.")
@PrintFunctionName
def ReadUserContext() -> str:
    """
    Read and return the content of CloudPII/UserContext/user-memory.md.

    Returns:
        str: Content of user-memory.md or error message if not found.
    """
    possible_paths = [
        r"CloudPII\UserContext\user-memory.md",
        r"./CloudPII\UserContext\user-memory.md",
        r"../CloudPII\UserContext\user-memory.md",
        r"../../CloudPII\UserContext\user-memory.md",
        "CloudPII/UserContext/user-memory.md",
        "./CloudPII/UserContext/user-memory.md"
    ]

    for path in possible_paths:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                    print(f"[OK] Successfully read user-memory.md from {path}")
                    return content
            except Exception as e:
                return f"Error reading user-memory.md at {path}: {str(e)}"

    return "Error: CloudPII\\UserContext\\user-memory.md file not found."


# Standard tool module structure
toolsBasic = [ReadProjectContext, ReadUserContext]
toolsIntermediate = []
toolsAdvance = []

tools = toolsAdvance + toolsIntermediate + toolsBasic


@PrintFunctionName
def ToolsList():
    """
    Return the list of tools provided by this module.

    Returns:
        List: List of tool functions.
    """
    global tools
    return tools
