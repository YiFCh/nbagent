import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def probe():
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "scout.mcp_server"]
    )
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        await client.initialize()
        tools = await client.list_tools()
        assert [tool.name for tool in tools.tools] == ["evidence"]
        result = await client.call_tool("evidence", {"job_id": "J01", "query": "SQL"})
        assert not result.isError and "SQL" in result.content[0].text
        print(result.content[0].text)


if __name__ == "__main__":
    asyncio.run(probe())
