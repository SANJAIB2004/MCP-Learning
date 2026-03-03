import asyncio
import os
import json
from dotenv import load_dotenv
from groq import Groq

from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp import ClientSession

load_dotenv()

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY")) 

async def main():
    server = StdioServerParameters(
        command="uv",
        args=["run", "python", "mcp_db_tool.py"]
    )

    async with stdio_client(server) as (r, w):
        async with ClientSession(r, w) as session:
            await session.initialize()

            mcp_tools = await session.list_tools()

            # Convert MCP tools to OpenAI-style tool schema (Groq uses OpenAI format)
            tools = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description or "MCP tool",
                        "parameters": t.inputSchema,
                    },
                }
                for t in mcp_tools.tools
            ]

            response = groq_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": "You are an assistant that uses tools when necessary."},
                    {"role": "user", "content": "Update the task titled Understanded the MCP workflow"}
                ],
                tools=tools,
                tool_choice="auto"
            )

            message = response.choices[0].message

            # Check if tool call exists
            if message.tool_calls:
                tool_call = message.tool_calls[0]
                print("Executing MCP tool:", tool_call.function.name)

                args = json.loads(tool_call.function.arguments)

                result = await session.call_tool(
                    tool_call.function.name,
                    args
                )

                print("MCP result:", result)
            else:
                print("Model response:", message.content)

asyncio.run(main())