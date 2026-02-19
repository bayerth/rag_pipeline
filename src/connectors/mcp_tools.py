import requests
from openai import OpenAI
from src.connectors.openai_rag_client import OpenAIClient
from src.connectors.llmconnector import logger


class LMStudioClient(OpenAIClient):
    def __init__(self, base_url="http://localhost:1234/v1", model=None, api_key="lm-studio", **kwargs):
        self.base_url = base_url
        client = OpenAI(base_url=base_url, api_key=api_key)
        # If model is not provided, we might want to fetch it later or use a default
        super().__init__(client, model=model, **kwargs)

    def check_server_response(self):
        """Checks if the LM Studio server is responding."""
        try:
            # LM Studio /v1/models is a good endpoint to check
            response = requests.get(f"{self.base_url}/models", timeout=5)
            if response.status_code == 200:
                self.logger.info(f"Server at {self.base_url} is responding.")
                return True
            else:
                self.logger.warning(f"Server at {self.base_url} responded with status code {response.status_code}.")
                return False
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to connect to server at {self.base_url}: {e}")
            return False

    def list_models(self):
        """Lists all models available on the LM Studio server."""
        try:
            models_page = self.client.models.list()
            # The response is a SyncCursorPage[Model]
            models_dict = {model.id: model.model_dump() if hasattr(model, 'model_dump') else model.__dict__ for model in
                           models_page.data}
            self.logger.info(f"Available models: {list(models_dict.keys())}")
            return models_dict
        except Exception as e:
            self.logger.error(f"Failed to list models from {self.base_url}: {e}")
            return {}


"""
Tools for MCP / OpenAI-compatible API: list models by URL.
"""

import json
import urllib.request
from typing import Any


class ModelLister:
    """
    Fetches the list of models from an OpenAI-compatible API base URL
    and returns a dict keyed by model id.
    """

    def __init__(self, base_url: str = "http://localhost:1234/v1"):
        """
        Args:
            base_url: Base URL of the API (e.g. "http://localhost:1234/v1").
                      Trailing slashes are normalized.
        """
        self.base_url = base_url.rstrip("/")

    def list_models(self) -> dict[str, Any]:
        """
        GET {base_url}/models and return a dict: model_id -> model object.

        Expects API response shape:
            { "object": "list", "data": [ { "id": "...", "object": "model", "owned_by": "..." }, ... ] }

        Returns:
            Dict with each model's "id" as key and the full model object as value, e.g.:
            { "deepseek/deepseek-r1-distill-qwen-14b": {"id": "...", "object": "model", "owned_by": "..."}, ... }
            Empty dict on error or if the API returns no models.
        """
        url = f"{self.base_url}/models"
        result: dict[str, Any] = {}

        try:
            req = urllib.request.Request(url, method="GET")
            req.add_header("Accept", "application/json")
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode())
        except Exception:
            return result

        items = data.get("data")
        if not isinstance(items, list):
            return result

        for item in items:
            if isinstance(item, dict) and "id" in item:
                result[item["id"]] = item

        return result
