from lib.mcp_server.mcp_server import get_mcp_server
from engines.engines import DEFAULT_ENGINE

if __name__ == "__main__":
    mcp_server = get_mcp_server(DEFAULT_ENGINE)
    mcp_server.run(transport='stdio')
