import uvicorn
from mcp.server.mcpserver import MCPServer

from mcp_concierge import SetupPage, with_setup_page

server = MCPServer("Weather")


@server.tool()
def forecast(city: str) -> str:
    return f"Sunny in {city}"


app = with_setup_page(
    server.streamable_http_app(),
    "/mcp",
    SetupPage("Weather", examples=["What's the weather in Rome tomorrow?", "Will it rain this weekend?"]),
)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8765)
