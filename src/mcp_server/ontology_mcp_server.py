import os
import logging
import json
from typing import List, Dict, Any, Optional

from fastmcp import FastMCP
from src.mcp_server import startup
from src.provider.ontology_provider import FileOntologyProvider

# Create an MCP server
mcp = FastMCP("Ontology-Server")

# Configure logging
logger = logging.getLogger("ontology_mcp_server")

# Path to the ontology file
DEFAULT_ONTOLOGY_FILE = os.path.join("data", "ontology", "ontology_base.json")
DEFAULT_CONFIG_FILE = os.path.join("data", "ontology", "ontology_provider_config.json")

ontology_file_path = DEFAULT_ONTOLOGY_FILE
llm_configuration = os.getenv("ONTOLOGY_LLM_CONFIG", "local")

# Initialize Ontology Provider
_provider: Optional[FileOntologyProvider] = None
_llm_client: Any = None


def get_provider() -> FileOntologyProvider:
    global _provider
    if _provider is None:
        logger.info(f"Initializing FileOntologyProvider with {ontology_file_path}")
        _provider = FileOntologyProvider(ontology_file_path, logger=logger)
    return _provider


def get_llm_client(config_name: Optional[str] = None):
    global _llm_client, llm_configuration
    if config_name is not None and config_name != llm_configuration:
        llm_configuration = config_name
        _llm_client = None

    if _llm_client is None:
        config_path = DEFAULT_CONFIG_FILE
        logger.info(f"Loading LLM configuration '{llm_configuration}' from {config_path}")
        try:
            with open(config_path, "r") as f:
                configs = json.load(f)

            if llm_configuration not in configs:
                logger.error(
                    f"Configuration '{llm_configuration}' not found in {config_path}. Available: {list(configs.keys())}"
                    )
                return None

            conf = configs[llm_configuration]
            model_name = conf.get("model_name")
            connector_class = conf.get("connector_class")
            api_key_name = conf.get("api_key_name")
            api_key = os.getenv(api_key_name) if api_key_name else None
            url = conf.get("url")

            logger.info(
                f"Initializing LLM client {connector_class} with model {model_name} from config {llm_configuration}"
                )

            if connector_class == "LMStudioClient":
                from src.connectors.lmstudio_client import LMStudioClient
                _llm_client = LMStudioClient(model=model_name, base_url=url, api_key=api_key)
            elif connector_class == "OpenAIClient":
                from src.connectors.openai_rag_client import OpenAIClient
                from openai import OpenAI
                client = OpenAI(base_url=url, api_key=api_key)
                _llm_client = OpenAIClient(client, model=model_name)
            else:
                logger.error(f"Unknown connector class: {connector_class}")
        except Exception as e:
            logger.error(f"Error loading LLM client: {e}")

    return _llm_client


@mcp.tool()
def get_ontology_structure() -> List[Dict[str, Any]]:
    """
    Returns the overall schema of the ontology, including node classes and their relationships.
    Useful for understanding the high-level organization of the data.
    """
    return get_provider().get_ontology_structure()


@mcp.tool()
def get_ontology_classes() -> List[str]:
    """
    Returns a list of all Node Class IDs defined in the ontology.
    Use this to see what types of entities (e.g., 'Person', 'Company', 'Event') are available.
    """
    return get_provider().get_ontology_classes()


@mcp.tool()
def get_node_by_name(node_id: str) -> Dict[str, Any]:
    """
    Retrieves detailed information for a specific node by its ID.
    The ID is typically a unique string identifying an instance in the ontology.
    
    Args:
        node_id: The unique identifier for the node.
    """
    return get_provider().get_node_by_name(node_id)


@mcp.tool()
def get_instances_by_class(class_id: str) -> List[Dict[str, Any]]:
    """
    Returns all instances belonging to a specific class ID.
    Use this to list all items of a certain type, such as all 'Project' or 'Employee' nodes.
    
    Args:
        class_id: The ID of the class to retrieve instances for.
    """
    return get_provider().get_instances_by_class(class_id)


@mcp.tool()
def get_adjacent_node_descriptions(node_id: str, edge_type: str) -> List[Dict[str, Any]]:
    """
    Finds nodes connected to a given node via a specific edge type and returns their descriptions.
    This is useful for traversing the graph (e.g., finding all 'part_of' or 'related_to' connections).
    
    Args:
        node_id: The ID of the starting node.
        edge_type: The type of relationship to follow.
    """
    return get_provider().get_adjacent_node_descriptions(node_id, edge_type)


@mcp.tool()
def complex_query(question: str) -> str:
    """
    Processes a natural language question using a RAG (Retrieval-Augmented Generation) approach
    over the ontology. This tool retrieves relevant ontology structure and instances to provide
    a comprehensive answer.
    
    Args:
        question: The natural language question to ask about the ontology data.
    """
    global _llm_client
    if _llm_client is None:
        _llm_client = get_llm_client()
    logger.info(f"complex_query called with question: {question}")
    answer, _ = get_provider().complex_query(question, _llm_client)
    return answer


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run the Ontology MCP Server.")
    parser.add_argument(
            "--port",
            type=int,
            default=3005,
            help="Port to listen on (default: 3005)"
            )
    parser.add_argument(
            "--log-level",
            type=str,
            default="DEBUG",
            help="Logging level (default: DEBUG)"
            )
    parser.add_argument(
            "--ontology-file",
            type=str,
            default=DEFAULT_ONTOLOGY_FILE,
            help=f"Path to the ontology JSON file (default: {DEFAULT_ONTOLOGY_FILE})"
            )
    parser.add_argument(
            "--configuration",
            type=str,
            default=os.getenv("ONTOLOGY_LLM_CONFIG", "local"),
            help="LLM configuration name (default: local or ONTOLOGY_LLM_CONFIG)"
            )
    args = parser.parse_args()

    ontology_file_path = args.ontology_file
    llm_configuration = args.configuration

    startup.main(mcp, port=args.port, log_level=args.log_level)
