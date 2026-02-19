from fastmcp import FastMCP
from src.mcp_server import startup
from src.provider.spo_retriever import SPORetriever
from src.provider.uni_module_retriever import ModuleRetriever
import logging

# Create an MCP server
mcp = FastMCP("SPO-Server")

# Configure logging
logger = logging.getLogger("mcp_server")

# Initialize the retriever with injected logger
retriever = SPORetriever(logger=logger)
module_retriever = ModuleRetriever(logger=logger)


@mcp.tool()
def get_table_of_contents() -> str:
    """Returns the table of contents from the Study and Examination Regulations (SPO)."""
    return retriever.get_table_of_contents()


@mcp.tool()
def get_paragraph(paragraph_id: str) -> str:
    """
    Returns the content of a specific paragraph from the SPO.
    
    Args:
        paragraph_id: The ID of the paragraph (e.g., '8', '§ 8', '§8').
    """
    return retriever.get_paragraph(paragraph_id)


@mcp.tool()
def get_paragraphs(paragraph_ids: list[str]) -> dict[str, str]:
    """
    Returns the content of multiple paragraphs from the SPO.

    Args:
        paragraph_ids: A list of paragraph IDs (e.g., ['8', '§ 9']).
    """
    return retriever.get_paragraphs(paragraph_ids)


@mcp.tool()
def get_modules_desc() -> str:
    """Returns all module numbers and titles."""
    return module_retriever.get_modules_desc()


@mcp.tool()
def get_module_desc(module_number: str) -> str:
    """
    Returns the description and lectures of a specific module.

    Args:
        module_number: The number of the module (e.g., '01', '16').
    """
    return module_retriever.get_module_desc(module_number)


@mcp.tool()
def get_modues_desc(module_numbers: list[str]) -> list[str]:
    """
    Returns a list of descriptions for multiple modules.

    Args:
        module_numbers: A list of module numbers (e.g., ['01', '02']).
    """
    return module_retriever.get_modues_desc(module_numbers)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run the UNI MCP Server.")
    parser.add_argument(
            "--port",
            type=int,
            default=3002,
            help="Port to listen on (default: 3002)"
            )
    parser.add_argument(
            "--log-level",
            type=str,
            default="DEBUG",
            help="Logging level (default: DEBUG)"
            )
    args = parser.parse_args()

    startup.main(mcp, port=args.port, log_level=args.log_level)
