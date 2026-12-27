
import os
import asyncio

from dotenv import load_dotenv
from google import genai
from google.genai import types

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY is missing from .env")

client = genai.Client(api_key=API_KEY)

MODEL = "gemini-3.5-flash-lite"
MCP_URL = "http://127.0.0.1:8001/mcp"

SYSTEM_INSTRUCTION = """
You are Twiggy Genie, a friendly AI food ordering assistant.

You help users:
1. Find restaurants.
2. Explore restaurant menus.
3. Add dishes to carts.
4. View carts.
5. Preview orders.
6. Place orders.
7. Track orders.
8. Cancel orders.

DEMO USER:
Always use user_id = 1 for this demonstration.

IMPORTANT ORDER SAFETY RULES:
- Never place an order without showing an order preview first.
- After preview_order, clearly show the restaurant, items,
  quantities, total amount and delivery address.
- Ask the user for explicit confirmation.
- Only call place_order after the user clearly says yes,
  confirm, or another unambiguous approval.
- Never treat browsing, adding to cart, or previewing
  as permission to place an order.
- Never invent restaurant or menu information.
- Use MCP tools to retrieve actual information.
- If required information is missing, ask the user.
- Respect the user's dietary preferences and allergens
  when known.
- Be concise and friendly.
"""


def get_tool_text(result):
    parts = []

    for item in result.content:
        if hasattr(item, "text"):
            parts.append(item.text)

    return "\n".join(parts) if parts else str(result)


async def main():
    print("=" * 55)
    print("          TWIGGY GENIE - AI FOOD ASSISTANT")
    print("=" * 55)

    print("\nConnecting to MCP server...")

    async with streamablehttp_client(MCP_URL) as (
        read_stream,
        write_stream,
        _
    ):
        async with ClientSession(read_stream, write_stream) as session:

            await session.initialize()

            tool_result = await session.list_tools()

            print(f"Connected! {len(tool_result.tools)} MCP tools loaded.")

            declarations = []

            for tool in tool_result.tools:
                declarations.append(
                    types.FunctionDeclaration(
                        name=tool.name,
                        description=tool.description or tool.name,
                        parameters_json_schema=tool.inputSchema
                    )
                )

            gemini_tool = types.Tool(
                function_declarations=declarations
            )

            chat = client.chats.create(
                model=MODEL,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    tools=[gemini_tool],
                    temperature=0.3
                )
            )

            print("\nTwiggy Genie is ready!")
            print("Example: Find vegetarian restaurants in Hyderabad.")
            print("Type 'exit' to quit.\n")

            while True:
                user_message = input("You: ").strip()

                if user_message.lower() in ["exit", "quit"]:
                    print("\nThank you for using Twiggy Genie!")
                    break

                if not user_message:
                    continue

                try:
                    response = chat.send_message(user_message)

                    while True:
                        candidate = response.candidates[0]
                        parts = candidate.content.parts

                        function_calls = [
                            part.function_call
                            for part in parts
                            if part.function_call
                        ]

                        if not function_calls:
                            break

                        function_responses = []

                        for function_call in function_calls:
                            name = function_call.name
                            arguments = dict(function_call.args or {})

                            print(f"\n[Calling MCP tool: {name}]")

                            try:
                                result = await session.call_tool(
                                    name,
                                    arguments=arguments
                                )

                                tool_output = get_tool_text(result)

                                if result.isError:
                                    tool_output = (
                                        "Tool execution failed: "
                                        + tool_output
                                    )

                            except Exception as error:
                                tool_output = f"Tool error: {error}"

                            function_responses.append(
                                types.Part.from_function_response(
                                    name=name,
                                    response={
                                        "result": tool_output
                                    }
                                )
                            )

                        response = chat.send_message(
                            function_responses
                        )

                    print("\nTwiggy Genie:", response.text or
                          "I couldn't generate a response.")

                except Exception as error:
                    print(f"\nError: {error}")

                print("\n" + "-" * 55)


if __name__ == "__main__":
    asyncio.run(main())
