import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main():
    url = "http://127.0.0.1:8001/mcp"

    async with streamablehttp_client(url) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            print("MCP connected successfully!")

            print("\nTesting search_restaurants...")
            result = await session.call_tool(
                "search_restaurants",
                arguments={
                    "city": "Hyderabad",
                    "cuisine": "",
                    "open_only": True,
                    "limit": 3
                }
            )

            for item in result.content:
                if hasattr(item, "text"):
                    print(item.text)

            if result.isError:
                print("\nTool call failed. Check the backend API.")
            else:
                print("\nSUCCESS: Restaurant search tool works!")


if __name__ == "__main__":
    asyncio.run(main())