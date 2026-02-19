# RAG Pipeline

A Python-based framework for building RAG (Retrieval-Augmented Generation) pipelines.

## Project Structure

- `src/connectors`: LLM and API connection clients.
- `src/provider`: Data retrieval and processing providers.
- `data/`: Storage for ontology and module data.
- `notebooks/`: Jupyter notebooks for development and demonstration.

## Connectors

The `src/connectors` folder contains clients for various LLM providers and external services:

- `LLMCClient` (in `llmconnector.py`): Abstract base class for LLM clients.
- `OpenAIClient` (in `openai_client.py`): Client for OpenAI APIs.
- `LMStudioClient` (in `lmstudio_client.py`): Client for LM Studio (local LLM).
- `GeminiClient` (in `gemini_client.py`): Client for Google Gemini.
- `XAIClient` (in `xai_client.py`): Client for xAI.
- `OllamaClient` (in `ollama_client.py`): Client for Ollama.
- `DBSmardConnector` (in `db_smard_connector.py`): Connector for SMARD power market data.

## Providers

The `src/provider` folder contains classes that provide specific data or functionality to the RAG pipeline:

- `WolframAlphaProvider` (in `wolfram_alpha_provider.py`):
    - `SimpleSearch`: Returns raw content (images/text) from Wolfram Alpha.
    - `LLMSearch`: Returns text responses optimized for LLMs.
- `OntologyProvider` (in `ontology_provider.py`): Wrapper for interacting with internal ontology objects.
- `ModuleRetriever` (in `uni_module_retriever.py`): Retrieves university module descriptions and lecture info.

## Setup

1. Configure environment variables in a `.env` file.
    - For Wolfram Alpha: `WOLFRAM_SIMPLE_SEARCH` and `WOLFRAM_LLM_SEARCH`.
