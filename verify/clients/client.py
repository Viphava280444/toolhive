"""Connect with the Python SDK in both protocol modes and print what the client received. Usage: client.py <url>"""
import asyncio
import json
import sys

from mcp import Client


async def main() -> None:
    for mode in ("legacy", "auto"):
        async with Client(sys.argv[1], mode=mode) as client:
            tools = [tool.name for tool in (await client.list_tools()).tools]
            print(json.dumps({"client": f"python {mode}", "version": client.protocol_version,
                              "instructions": client.instructions, "tools": sorted(tools)}), flush=True)


asyncio.run(main())
