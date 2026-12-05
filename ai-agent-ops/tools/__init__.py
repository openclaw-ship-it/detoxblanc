"""Toolbox agents can call.

Each tool is a plain function with typed args. Agents don't invoke tools
directly via the Anthropic tool-use protocol yet (would need refactoring base
Agent to multi-turn); for now, scripts can import and use these to post-process
agent output or prepare agent input.
"""
from .file_tools import read_file, write_file, list_files
from .gmail_tools import GmailStub
from .sheet_tools import SheetStub
from .doc_tools import DocStub
from .thesun_tools import TheSunApiStub
from .safety import check_prompt_safety, scrub_pii

__all__ = [
    "read_file",
    "write_file",
    "list_files",
    "GmailStub",
    "SheetStub",
    "DocStub",
    "TheSunApiStub",
    "check_prompt_safety",
    "scrub_pii",
]
