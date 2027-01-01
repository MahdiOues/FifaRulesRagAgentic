import asyncio, sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = str(Path(__file__).with_name("mcp_server.py"))

async def main():
    params = StdioServerParameters(command=sys.executable, args=[SERVER])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("tools:", [t.name for t in (await session.list_tools()).tools])
            for sql in ["SELECT name, city FROM teams", "DELETE FROM teams"]:
                result = await session.call_tool("query_database", {"sql": sql})
                print(result.content[0].text)

asyncio.run(main())