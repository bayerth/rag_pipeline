import os
import logging
from typing import Optional

from fastmcp import FastMCP
from src.mcp_server import startup
from src.provider.wolfram_alpha_provider import LLMSearch

# Create an MCP server
mcp = FastMCP("Wolfram-Alpha-LLM-Server")

# Configure logging
logger = logging.getLogger("wolfram_mcp_server")


@mcp.tool()
def wolfram_search(query: str, app_id: Optional[str] = None, app_name: Optional[str] = None) -> str:
    """
    Performs a search against Wolfram Alpha using the LLM API.
    
    Args:
        query: The search query.
        app_id: Optional Wolfram Alpha AppID.
        app_name: Optional App name to look up in environment variables.
                  Defaults to WOLFRAM_LLM_SEARCH if neither app_id nor app_name is provided.
    """
    logger.debug(f"wolfram_search called with query: {query}, app_id: {app_id}, app_name: {app_name}")

    try:
        search = LLMSearch(app_id=app_id, app_name=app_name)
        result = search.execute_query(query)
        return result
    except Exception as e:
        logger.error(f"Error executing Wolfram search: {e}")
        return f"Error: {str(e)}"


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run the Wolfram Alpha MCP Server.")
    parser.add_argument(
            "--port",
            type=int,
            default=3004,
            help="Port to listen on (default: 3004)"
            )
    parser.add_argument(
            "--log-level",
            type=str,
            default="DEBUG",
            help="Logging level (default: DEBUG)"
            )
    args = parser.parse_args()

    startup.main(mcp, port=args.port, log_level=args.log_level)
