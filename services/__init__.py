def __init__(self):
        # ТЕКСЕРУ: Басқа серверлер кедергі жасамауы үшін тек "pg"-ді қалдырамыз
        self.servers_config = {
            "pg": StdioServerParameters(command="python", args=["mcp_servers/db_server.py"])
        }
        self.registry = {}