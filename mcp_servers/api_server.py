import asyncio
from mcp.server import Server
from mcp.types import Tool, TextContent
import mcp.server.stdio

app = Server("custom-api-server")

@app.list_tools()
async def list_tools():
    return [
        Tool(
            name="get_weather",
            description="Қала аты бойынша ауа райын анықтау (API симуляциясы)",
            inputSchema={
                "type": "object",
                "properties": {"city": {"type": "string"}},
                "required": ["city"]
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict):
    if name == "get_weather":
        city = arguments.get("city", "Алматы")
        return [TextContent(type="text", text=f"🌤️ {city} қаласында ауа райы тамаша, +22°C. Жел шығыстан 3 м/с.")]
    raise ValueError("Құрал табылмады")

async def main():
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())