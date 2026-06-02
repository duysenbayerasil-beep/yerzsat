import asyncio
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from mcp.server import Server
from mcp.server.sse import SseServerTransport

BEARER_TOKEN = "my_super_secret_mcp_token_2026"
security = HTTPBearer()

app = FastAPI(title="MCP SSE Server")
mcp_server = Server("sse-secure-server")
sse_transport = SseServerTransport("/mcp/messages")

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if credentials.credentials != BEARER_TOKEN:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Bearer Токен қате!")

@mcp_server.list_tools()
async def list_tools():
    return [{
        "name": "secure_ping",
        "description": "Қауіпсіз желілік тексеріс",
        "inputSchema": {"type": "object", "properties": {}}
    }]

@app.get("/mcp/sse", dependencies=[Depends(verify_token)])
async def sse_endpoint():
    async with sse_transport.connect_sse() as (sse_handle, write_stream):
        await mcp_server.run(sse_handle, write_stream, mcp_server.create_initialization_options())

@app.post("/mcp/messages", dependencies=[Depends(verify_token)])
async def messages_endpoint():
    pass

if __name__ == "__main__":
    import uvicorn
    uoricorn.run(app, host="0.0.0.0", port=8000)