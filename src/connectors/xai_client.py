import time
from xai_sdk.chat import user as xai_user, system as xai_system
from src.connectors.llmconnector import LLMCClient


class XAIClient(LLMCClient):
    """Client for xAI (Grok) using OpenAI-compatible API.

    Notes
    - Uses OpenAI Python SDK with `base_url` set to `https://api.x.ai`.
    - Default model can be overridden; common choices: "grok-2-latest" or similar.
    - Maintains chat history like the OpenAI client.
    """

    def call_client(
            self,
            user_message,
            system_message=None,
            ignore_history=False,
            temperature=0,
            retrieved_information=None,
            write_to_file=False,
            **kwargs,
            ):
        # Build chat using xai_sdk's chat interface
        try:
            start = time.time()
            chat = self.client.chat.create(model=self.model)

            # Rehydrate prior history unless ignored
            if not ignore_history and self.history:
                self.logger.debug(f"history: {self.history}")
                for msg in self.history:
                    role = msg.get("role")
                    content = msg.get("content", "")
                    if not content:
                        continue
                    if role == "system":
                        chat.append(xai_system(content))
                    elif role == "user":
                        chat.append(xai_user(content))
                    elif role == "assistant":
                        # xai_sdk does not have an explicit assistant appender; append as system note for context
                        chat.append(xai_system(f"Assistant: {content}"))

            # Optional current system message
            if system_message is not None:
                self.logger.debug(f"System message: {system_message}")
                chat.append(xai_system(system_message))
                if not ignore_history:
                    self.history.append({"role": "system", "content": system_message})

            # Compose current user message (optionally enriched)
            if retrieved_information is not None:
                self.logger.debug(f"Retrieved information: {retrieved_information}")
                user_payload = f"{user_message}. Here is ontology retrieved information based on the topic: {retrieved_information}"
            else:
                user_payload = user_message
            self.history.append({"role": "user", "content": user_payload})

            chat.append(xai_user(user_payload))

            # Call the model per xai_sdk spec
            response = chat.sample()
            end = time.time()
            self.response = response
            runtime = end - start
            self.logger.debug(f"xAI Request took {runtime:.2f} seconds")

            if write_to_file or self.write_to_file:
                # Persist a simplified trace of the conversation
                to_save = [] if ignore_history else list(self.history)
                # if system_message is not None:
                #     to_save.append({"role": "system", "content": system_message})
                to_save.append({"role": "user", "content": user_payload})
                self.write_json(to_save, filename=self.filename)

        except Exception as e:
            self.logger.error(f"xAI API call failed: {e}")
            return None, None, None, 0, 0.0

        response_message = getattr(response, "content", None)
        if not response_message:
            # Fallback for unexpected shapes
            response_message = "No response from Grok."
        self.logger.debug(f"xAI Respond: {response_message}")

        # xai_sdk `sample()` returns an object with `.content`
        prompt_tokens = 0
        completion_tokens = 0
        reasoning_tokens = 0
        try:
            prompt_tokens = response.usage.prompt_tokens
            completion_tokens = response.usage.completion_tokens
            reasoning_tokens = response.usage.reasoning_tokens
        except Exception as e:
            self.logger.error(f"Error while determining token count: {e}")

        # Maintain our local history for future calls
        self.history.append({"role": "assistant", "content": response_message})

        return response_message, prompt_tokens, completion_tokens, reasoning_tokens, runtime
