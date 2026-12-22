"""A backend on the Python SDK 1.x, which speaks only the Legacy protocol. Usage: legacy_backend.py <port>"""
import sys

from mcp.server.fastmcp import FastMCP

server = FastMCP("git", instructions="Use git.", host="127.0.0.1", port=int(sys.argv[1]))


@server.tool()
def clone() -> str:
    return "cloned"


server.run(transport="streamable-http")
