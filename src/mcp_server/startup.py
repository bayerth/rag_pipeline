import logging
import socket
import sys
import fastmcp
from fastmcp import FastMCP


def is_port_in_use(port: int) -> bool:
    """Check if a port is already in use."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0


def setup_logging(log_level: str = "INFO"):
    """Configure basic logging."""
    logging.basicConfig(
            level=getattr(logging, log_level.upper()),
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            )


def main(mcp: FastMCP, port: int, transport: str = "streamable-http", log_level: str = "INFO"):
    """Run an MCP Server with common setup."""
    setup_logging(log_level)
    logger = logging.getLogger(mcp.name)

    if is_port_in_use(port):
        logger.error(f"Port {port} is already in use. Exiting.")
        sys.exit(1)

    logger.info(f"Starting {mcp.name} MCP Server on port {port}")
    logger.info(f"Endpoint will be: http://localhost:{port}/mcp")
    logger.info(f"Log level set to: {log_level}")

    fastmcp.settings.port = port
    mcp.settings.port = port
    mcp.run(transport=transport)

    return 0
