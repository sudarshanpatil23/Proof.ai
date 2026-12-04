import asyncio
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    server = StdioServerParameters(command=sys.executable, args=["mcp_server.py"])
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("MCP CONNECTION SUCCESSFUL", flush=True)
            tools = await session.list_tools()
            for tool in tools.tools:
                print("Testing:", tool.name, flush=True)
                args = {"case_id": "case_001_invalid"}
                if tool.name == "verify_full_case":
                    args["use_ai"] = False
                result = await session.call_tool(tool.name, arguments=args)
                print("FAILED" if result.isError else "SUCCESS", flush=True)
                if result.isError or tool.name == "verify_full_case":
                    print(result.model_dump_json(indent=2))

if __name__ == "__main__":
    asyncio.run(main())
