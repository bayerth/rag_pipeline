import time
import requests
import json
from src.connectors.llmconnector import LLMCClient
from src.connectors.llmconnector import logger

MAC_STUDIO_URL = "http://192.168.178.95:1234"
TOKEN_DEV_BAYER = "sk-lm-fxWPcVe9:3oFQNF8wO68jfPtTxABn"


class LMStudioClient(LLMCClient):
    """Low level client for LM Studio with tool usage
    
    Defaults to Mac Studio configuration if not provided.
    """

    def __init__(self, model, base_url=MAC_STUDIO_URL, api_key=TOKEN_DEV_BAYER, integrations=None, **kwargs):
        # We don't use the standard openai client here, but LLMCClient expects it as first arg.
        # We pass None and handle requests ourselves.
        super().__init__(client=None, model=model, **kwargs)
        self.base_url = base_url + "/api/v1/chat"
        self.api_key = api_key
        self.logger.debug(f"URL: {self.base_url}")
        self.integrations = integrations if integrations is not None else []

    def call_client(self, user_message, system_message=None, ignore_history=False, temperature=0,
                    model=None, write_to_file=False, **kwargs
                    ):

        """Orchestrates API call; returns response, tokens, and runtime"""
        input_data = []
        if not ignore_history:
            # LLMCClient.history stores role/content pairs.
            # The API expects list of {"type": "text", "content": "..."} or just strings.
            # Based on example: "input": [{"type": "text", "content": "..."}, ...]
            # System prompt is added separately.
            for entry in self.history:
                input_data.append({"type": "text", "content": entry["content"]})
        input_data.append({"type": "text", "content": user_message})
        if system_message is not None:
            self.system_message = system_message
            self.logger.debug("System message changed")
        system_prompt = self.system_message if self.system_message is not None else "You are a helpful assistant."
        self.logger.debug(f"System prompt: {system_prompt}")
        payload = {
                "model": model if model is not None else self.model,
                "input": input_data,
                "system_prompt": system_prompt,
                "integrations": self.integrations,
                "context_length": kwargs.get("context_length", 8000),
                "temperature": temperature,
                "store": False
                }

        headers = {
                "Content-Type": "application/json"
                }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        try:
            start = time.time()
            response = requests.post(
                    self.base_url,
                    headers=headers,
                    json=payload,
                    timeout=kwargs.get("timeout", 60)
                    )
            response.raise_for_status()
            data = response.json()
            end = time.time()
            runtime = end - start
            self.logger.debug(f"LM Studio Request took {runtime} seconds")
        except Exception as e:
            self.logger.error(f"LM Studio API call failed: {e}")
            return None, 0, 0, 0, 0

        # The response format from this specific LM Studio API endpoint /api/v1/chat 
        # needs to be checked. Assuming it's similar to OpenAI or based on the example.
        # The example in the issue description doesn't show the response structure, 
        # only the request.

        # Based on typical LM Studio responses:
        response_message = ""
        prompt_tokens = 0
        completion_tokens = 0
        reasoning_tokens = 0

        if "choices" in data and len(data["choices"]) > 0:
            choice = data["choices"][0]
            if "message" in choice:
                response_message = choice["message"].get("content", "")
            elif "text" in choice:
                response_message = choice.get("text", "")
        elif "output" in data:
            if isinstance(data["output"], list):
                for item in data["output"]:
                    if item.get("type") == "message":
                        response_message = item.get("content", "")
            else:
                response_message = data["output"]
        elif "content" in data:
            # Some local APIs return content directly
            response_message = data["content"]

        if "usage" in data:
            prompt_tokens = data["usage"].get("prompt_tokens", 0)
            completion_tokens = data["usage"].get("completion_tokens", 0)
            reasoning_tokens = data["usage"].get("reasoning_tokens", 0)
        elif "stats" in data:
            prompt_tokens = data["stats"].get("input_tokens", 0)
            reasoning_tokens = data["stats"].get("reasoning_output_tokens", 0)
            # OpenAI's completion_tokens usually includes reasoning tokens if not separated, 
            # but LLMCClient expects them separated.
            # total_output_tokens includes reasoning
            total_output = data["stats"].get("total_output_tokens", 0)
            completion_tokens = total_output - reasoning_tokens
            tokens_per_second = data["stats"].get("tokens_per_second", 0)
            time_to_first_token = data['stats'].get("time_to_first_token_seconds", 0)
            self.logger.debug(
                f"tokens_per_second: {tokens_per_second:,.1f}, time_to_first_token: {time_to_first_token:.3f}"
                )

        self.logger.debug(f"LM Studio Respond: {response_message}")
        self.history.append({"role": "user", "content": user_message})
        self.history.append({"role": "assistant", "content": response_message})

        if write_to_file:
            self.write_json(self.history, filename=self.filename)

        return response_message, prompt_tokens, completion_tokens, reasoning_tokens, runtime


class StatefulLMStudioClient(LMStudioClient):
    """
    A stateful client for LM Studio that uses the server-side conversation store.
    
    It sets "store": True in the request and uses the "response_id" from the 
    response to maintain context via "previous_response_id" in subsequent requests.
    """

    def __init__(self, model, base_url=MAC_STUDIO_URL, api_key=TOKEN_DEV_BAYER, integrations=None, **kwargs):
        super().__init__(model, base_url, api_key, integrations, **kwargs)
        self.last_response_id = None

    def clear_history(self, reset_counters=False):
        """Clears both local history and the server-side state reference."""
        super().clear_history(reset_counters)
        self.last_response_id = None

    def call_client(self, user_message, system_message=None, ignore_history=False, temperature=0,
                    model=None, write_to_file=False, **kwargs
                    ):
        """
        Orchestrates API call with state management.
        """
        # If ignore_history is True, we reset the state for this call
        if ignore_history:
            self.last_response_id = None

        payload = {
                "model": model if model is not None else self.model,
                "input": user_message,
                "system_prompt": system_message if system_message is not None else "You are a helpful assistant.",
                "integrations": self.integrations,
                "context_length": kwargs.get("context_length", 8000),
                "temperature": temperature,
                "store": True
                }

        if self.last_response_id:
            payload["previous_response_id"] = self.last_response_id

        headers = {
                "Content-Type": "application/json"
                }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        try:
            start = time.time()
            response = requests.post(
                    self.base_url,
                    headers=headers,
                    json=payload,
                    timeout=kwargs.get("timeout", 60)
                    )
            response.raise_for_status()
            data = response.json()
            end = time.time()
            runtime = end - start
            self.logger.debug(f"Stateful LM Studio Request took {runtime} seconds")
        except Exception as e:
            self.logger.error(f"Stateful LM Studio API call failed: {e}")
            return None, 0, 0, 0, 0

        # Extract response message and stats
        response_message = ""
        prompt_tokens = 0
        completion_tokens = 0
        reasoning_tokens = 0

        # Update last_response_id from response
        self.last_response_id = data.get("response_id")

        if "output" in data:
            if isinstance(data["output"], list):
                for item in data["output"]:
                    if item.get("type") == "message":
                        response_message = item.get("content", "")
                    elif item.get("type") == "reasoning":
                        # Optionally handle reasoning content if needed in the future
                        pass
            else:
                response_message = data["output"]
        elif "choices" in data and len(data["choices"]) > 0:
            # Fallback for standard OpenAI-like response if "output" is missing
            choice = data["choices"][0]
            if "message" in choice:
                response_message = choice["message"].get("content", "")

        # Extract tokens
        if "stats" in data:
            prompt_tokens = data["stats"].get("input_tokens", 0)
            reasoning_tokens = data["stats"].get("reasoning_output_tokens", 0)
            total_output = data["stats"].get("total_output_tokens", 0)
            completion_tokens = total_output - reasoning_tokens
        elif "usage" in data:
            prompt_tokens = data["usage"].get("prompt_tokens", 0)
            completion_tokens = data["usage"].get("completion_tokens", 0)
            reasoning_tokens = data["usage"].get("reasoning_tokens", 0)

        self.logger.debug(f"Stateful LM Studio Response: {response_message} (ID: {self.last_response_id})")

        # We still maintain local history for consistency with LLMCClient
        self.history.append({"role": "user", "content": user_message})
        self.history.append({"role": "assistant", "content": response_message})

        if write_to_file:
            self.write_json(self.history, filename=self.filename)

        return response_message, prompt_tokens, completion_tokens, reasoning_tokens, runtime
