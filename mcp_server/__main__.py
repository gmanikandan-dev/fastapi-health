import argparse
import os

from mcp_server.server import mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the fastapi-health MCP server.")
    parser.add_argument(
        "--http",
        action="store_true",
        help="Serve Streamable HTTP on MCP_HOST:MCP_PORT instead of stdio.",
    )
    args = parser.parse_args()

    if args.http:
        import uvicorn

        from mcp_server.http import app

        uvicorn.run(
            app,
            host=os.getenv("MCP_HOST", "127.0.0.1"),
            port=int(os.getenv("MCP_PORT", "8001")),
        )
        return

    mcp.run()


if __name__ == "__main__":
    main()
