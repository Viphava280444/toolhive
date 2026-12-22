"""A backend on the Python SDK 2.x, which also speaks the 2026-07-28 protocol. Usage: modern_backend.py <port>"""
import sys

from mcp.server.mcpserver import MCPServer

server = MCPServer("jira", instructions="Use jira.")


@server.tool()
def create_issue() -> str:
    return "created"


server.run("streamable-http", host="127.0.0.1", port=int(sys.argv[1]))
