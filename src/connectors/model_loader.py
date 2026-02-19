import os
from openai import OpenAI
from src.connectors.openai_rag_client import OpenAIClient
from src.connectors.lmstudio_client import LMStudioClient
from src.connectors.ollama_client import OllamaClient
from src.connectors.llmconnector import logger

# Configuration for different environments
MODELS_CONFIG = {
        "mac_studio": {
                "base_url": "http://192.168.178.95:1234",
                "api_key": "sk-lm-fxWPcVe9:3oFQNF8wO68jfPtTxABn",  # TOKEN_DEV_BAYER
                },
        "local": {
                "base_url": "http://localhost:1234",
                "api_key": "not-needed",
                },
        "openai": {
                "base_url": None,  # Use default OpenAI URL
                "api_key": os.getenv("OPENAI_API_KEY"),
                },
        "ollama": {
                "host": "http://localhost:11434",
                }
        }


def load_openai_model(model_name, env="local", **kwargs):
    """
    Loads an OpenAI-compatible model (LM Studio, OpenAI, etc.)
    
    Args:
        model_name (str): The name of the model to use.
        env (str): The environment key from MODELS_CONFIG.
        **kwargs: Additional arguments for OpenAIClient.
        
    Returns:
        OpenAIClient: An instance of OpenAIClient.
    """
    config = MODELS_CONFIG.get(env)
    if not config:
        raise ValueError(f"Unknown environment: {env}")

    if env == "mac_studio":
        return LMStudioClient(model=model_name, **kwargs)

    client = OpenAI(
            base_url=config.get("base_url"),
            api_key=config.get("api_key")
            )

    return OpenAIClient(client, model=model_name, **kwargs)


def load_ollama_model(model_name, host=None, **kwargs):
    """
    Loads an Ollama model.
    
    Args:
        model_name (str): The name of the model to use.
        host (str): Optional host URL. Defaults to local ollama config.
        **kwargs: Additional arguments for OllamaClient.
        
    Returns:
        OllamaClient: An instance of OllamaClient.
    """
    if host is None:
        host = MODELS_CONFIG["ollama"]["host"]

    return OllamaClient(model=model_name, host=host, **kwargs)


def get_available_environments():
    """Returns the list of configured environments."""
    return list(MODELS_CONFIG.keys())
