import time
from src.connectors.llmconnector import LLMCClient


class OpenAIClient(LLMCClient):
    def call_client(self, user_message, system_message=None, ignore_history=False, temperature=0,
                    retrieved_information=None, model=None, write_to_file=False, **kwargs
                    ):
        message = [] if ignore_history else self.history
        self.logger.debug(f"history: {message}")

        if system_message is not None:
            message.append({"role": "system", "content": system_message})
        self.logger.debug(f"System message: {system_message}")

        if retrieved_information is not None:
            self.logger.debug(f"Retrieved information: {retrieved_information}")
            message.append(
                    {"role": "user",
                     "content": f"{user_message}. Here is ontology retrieved information based on the topic: {retrieved_information}"}
                    )
        else:
            message.append({"role": "user", "content": user_message})
        self.logger.debug(f"Retrieved information: {retrieved_information}")
        try:
            model = self.model if model is None else model
            start = time.time()
            response = self.client.chat.completions.create(
                    temperature=temperature,
                    messages=message,
                    model=model,
                    seed=42
                    )
            end = time.time()
            runtime = end - start
            self.logger.debug(f"GPT Request took {runtime} seconds")
        except Exception as e:
            self.logger.error(f"API call failed: {e}")
            return None, None, None, None, None

        prompt_tokens, completion_tokens = 0, 0
        if response and response.choices:
            try:
                prompt_tokens = response.usage.prompt_tokens
                # prompt_tokens = response.get("usage", {}).get("prompt_tokens")
                completion_tokens = response.usage.completion_tokens
                total_tokens = response.usage.total_tokens
                prompt_tokens = response.usage.prompt_tokens
                # self.logger.debug(
                #         f"Total tokens: {total_tokens}, Prompt tokens: {prompt_tokens}, Completion tokens: {completion_tokens}"
                #         )
            except Exception as e:
                self.logger.error(f"Error while determining token count: {e}")
            response_message = response.choices[0].message.content
            self.logger.debug(f"GPT Respond: {response_message}")
            self.history.append({"role": "assistant", "content": response_message})
        else:
            response_message = "Error: No valid response from API."
            self.logger.error(response_message)
        if write_to_file:
            # result = {"message": message, "response": response, "runtime": runtime}
            result = message
            self.write_json(result, filename=self.filename)
        return response_message, prompt_tokens, completion_tokens, 0, runtime
