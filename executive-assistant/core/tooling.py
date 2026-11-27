"""Shared MCP tool annotations (hints that clients like claude.ai use in their UI)."""
from mcp.types import ToolAnnotations

READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
READ_EXTERNAL = ToolAnnotations(readOnlyHint=True, openWorldHint=True)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)
GATED_EXTERNAL = ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=True)
