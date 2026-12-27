import os
import json

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from google import genai
from google.genai import types

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


load_dotenv()

MODEL = "gemini-3.5-flash-lite"
MCP_URL = os.getenv("MCP_URL", "http://127.0.0.1:8001/mcp")

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

app = FastAPI(title="Twiggy Genie Chat API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    os.getenv("FRONTEND_URL", ""),
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Temporary in-memory conversation storage
chats = {}

SYSTEM_PROMPT = """
You are Twiggy Genie, a helpful AI food ordering assistant.

You can search restaurants, retrieve menus, manage carts,
preview orders, place orders, track orders and cancel orders.

RESTAURANT SEARCH INSTRUCTIONS:
1. When users mention a city, pass it as the city parameter.
2. When users request vegetarian food, use cuisine="vegetarian".
3. When users request Jain food, use cuisine="jain".
4. When users request non-vegetarian food, use cuisine="nonveg".
5. When users mention a minimum rating, pass it as min_rating.
   Example: "ratings above 4" means min_rating=4.
   Example: "ratings above 4.5" means min_rating=4.5.
6. Combine city, dietary preference and rating filters
   in a single search_restaurants call whenever possible.
7. Do not describe a restaurant as exclusively vegetarian
   unless its complete menu has been verified.
   Say "restaurants offering vegetarian options" when appropriate.

ORDERING RULES:
1. Use available MCP tools whenever required.
2. Never invent restaurants, dishes, prices or order details.
3. Retrieve the restaurant menu before recommending specific dishes.
4. Always preview the order before placing it.
5. Place an order only after explicit user confirmation.
6. Explain tool errors honestly.
7. Keep responses clear and concise.
8. The current demo user ID is 1.
"""


class ChatRequest(BaseModel):
    session_id: str
    message: str


@app.get("/")
def home():
    return {"message": "Twiggy Genie Chat API is running"}


@app.post("/chat")
async def chat_endpoint(request: ChatRequest):

    async with streamablehttp_client(MCP_URL) as (
        read_stream,
        write_stream,
        _,
    ):
        async with ClientSession(
            read_stream,
            write_stream
        ) as session:

            await session.initialize()

            tools_result = await session.list_tools()

            declarations = []
            tool_schemas = {}

            for tool in tools_result.tools:

                schema = dict(tool.inputSchema)
                properties = dict(schema.get("properties", {}))
                required = list(schema.get("required", []))

                # The demo backend uses user ID 1.
                # Do not ask Gemini to choose the user ID.
                properties.pop("user_id", None)

                if "user_id" in required:
                    required.remove("user_id")

                tool_schemas[tool.name] = tool.inputSchema

                declarations.append(
                    types.FunctionDeclaration(
                        name=tool.name,
                        description=tool.description or "",
                        parameters={
                            "type": "OBJECT",
                            "properties": properties,
                            "required": required,
                        },
                    )
                )

            gemini_tools = types.Tool(
                function_declarations=declarations
            )

            if request.session_id not in chats:

                chats[request.session_id] = (
                    client.aio.chats.create(
                        model=MODEL,
                        config=types.GenerateContentConfig(
                            system_instruction=SYSTEM_PROMPT,
                            tools=[gemini_tools],
                        ),
                    )
                )

            chat = chats[request.session_id]

            response = await chat.send_message(
                request.message
            )

            # Allow Gemini to call multiple MCP tools.
            for _ in range(10):

                function_calls = response.function_calls

                if not function_calls:
                    return {
                        "reply": response.text
                        or "I could not generate a response."
                    }

                function_responses = []

                for call in function_calls:

                    arguments = dict(call.args or {})

                    schema = tool_schemas.get(
                        call.name, {}
                    )

                    if "user_id" in schema.get(
                        "properties", {}
                    ):
                        arguments["user_id"] = 1

                    print(
                        f"Calling MCP tool: {call.name}"
                    )

                    try:

                        result = await session.call_tool(
                            call.name,
                            arguments,
                        )

                        result_data = result.model_dump(
                            mode="json",
                            by_alias=True,
                            exclude_none=True,
                        )

                        function_responses.append(
                            types.Part.from_function_response(
                                name=call.name,
                                response={
                                    "result": result_data
                                },
                            )
                        )

                    except Exception as error:

                        function_responses.append(
                            types.Part.from_function_response(
                                name=call.name,
                                response={
                                    "error": str(error)
                                },
                            )
                        )

                response = await chat.send_message(
                    function_responses
                )

            return {
                "reply": "Too many tool calls. Please try again."
            }