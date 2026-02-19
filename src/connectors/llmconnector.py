import copy
import json
import time
import logging
import traceback
from abc import ABC, abstractmethod
from pathlib import Path


def default_log(log_string):
    """
    The individual function that consumes the log string.
    Replace this print with whatever logic you need (e.g. storing in a list).
    """
    print(f"------------------------ \n{log_string}")


class FunctionHandler(logging.Handler):
    """
    A logging handler that formats the record and passes the string
    to a provided function.
    """

    def __init__(self, sink_function):
        super().__init__()
        self.sink_function = sink_function

    def emit(self, record):
        try:
            msg = self.format(record)
            self.sink_function(msg)
        except Exception:
            self.handleError(record)


def get_print_logger(name="print_logger", msg_producer=default_log, level=logging.DEBUG):
    """Defines a logger that forwards output to a custom function."""
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Reset handlers to ensure the new format is applied immediately
    if logger.handlers:
        logger.handlers.clear()

    # Use the custom FunctionHandler instead of StreamHandler
    handler = FunctionHandler(msg_producer)

    formatter = logging.Formatter(
            fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
            )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger


logger = get_print_logger("LLM-Connector")


def append_to_json_file(message, filename=None):
    filename = filename if filename.endswith(".json") else filename + ".json"
    path = Path(filename)
    if path.exists():
        content = path.read_text(encoding="utf-8")
        if content.strip():
            data = json.loads(content)
            if not isinstance(data, dict):
                data = {}
            data[str(time.time())] = message
            path.write_text(json.dumps(data, indent=4), encoding="utf-8")


class LLMCClient(ABC):
    def __init__(self, client, model, system_messgage=None, filename=None, write_to_file=False, append=False,
                 temperature=0,
                 logger=logger
                 ):
        self.client = client
        self.model = model
        self.system_message = system_messgage
        self.temperature = temperature
        self.logger = logger if logger is not None else get_print_logger(name="LLM-Connector")
        self.total_prompt_tokens = 0
        self.total_completion_tokens = 0
        self.total_reasoning_tokens = 0
        self.total_runtime = 0
        self.history = []
        self.filename = filename
        self.write_to_file = write_to_file
        self.append = append
        self.response = None

    def get_client(self):
        return self.client

    def get_model(self):
        return self.model

    def get_history(self):
        return copy.deepcopy(self.history)

    def set_history(self, history):
        self.history = copy.deepcopy(history)

    def clear_history(self, reset_counters=False):
        self.history = []
        if reset_counters:
            self.reset_counters()

    def reset_counters(self):
        self.total_prompt_tokens = 0
        self.total_completion_tokens = 0
        self.total_reasoning_tokens = 0
        self.total_runtime = 0

    def reset(self):
        self.clear_history(reset_counters=True)
        self.system_message = None
        self.response = None

    def write_json(self, message, filename=None, append=False):
        # todo: check if append_to_json_file is better
        filename = filename if filename is not None else self.filename
        if filename and not filename.endswith(".json"):
            filename += ".json"
        try:
            append = append or self.append
            if append:
                append_to_json_file(filename=filename, message=message)
            else:
                Path(filename).write_text(json.dumps(message), encoding="utf-8")
        except Exception as e:
            logger.error(f"Error writing JSON file: {e}")
            logger.debug(f"Stacktrace:\n{traceback.format_exc()}")

    def write_history(self, filename):
        self.write_json(self.history, filename)

    def send_request(self, user_message, system_message=None, ignore_history=False, temperature=None, model=None,
                     write_to_file=False,
                     append=False,
                     **kwargs
                     ):
        model = model if model is not None else self.model
        temperature = temperature if temperature is not None else self.temperature
        logger.info(f"-- GPT Request started. Used model: {model}, temperature: {temperature} --")
        self.logger.debug(f"Prompt: {user_message}")
        start = time.time()
        response_msg, prompt_tokens, completion_tokens, reasoning_tokens, runtime = self.call_client(
                user_message,
                system_message=system_message,
                ignore_history=ignore_history,
                temperature=temperature,
                model=model,
                write_to_file=write_to_file,
                **kwargs
                )
        end = time.time()
        runtime = end - start
        if prompt_tokens is None:
            prompt_tokens = 0
        if completion_tokens is None:
            completion_tokens = 0
        if reasoning_tokens is None:
            reasoning_tokens = 0
        total_tokens = prompt_tokens + completion_tokens + reasoning_tokens
        output_tokens = completion_tokens + reasoning_tokens
        self.logger.info(
                f"runtime: {runtime:.3f}s, t/s: {output_tokens / runtime:.1f} , prompt_tokens: {prompt_tokens:,.0f}, completion_tokens: {completion_tokens:,.0f}, reasoning_tokens: {reasoning_tokens:,.0f}, output tokens: {output_tokens:,.0f}"
                )
        try:
            if write_to_file or self.write_to_file:
                # Persist a simplified trace of the conversation
                self.write_json(self.history, filename=self.filename)
        except Exception as e:
            self.logger.error(f"Error writing history: {e}")
            self.logger.debug(f"Stacktrace:\n{traceback.format_exc()}")

        self.total_runtime += runtime
        self.total_prompt_tokens += prompt_tokens
        self.total_completion_tokens += completion_tokens
        self.total_reasoning_tokens += reasoning_tokens
        return response_msg, prompt_tokens, completion_tokens, reasoning_tokens, runtime

    def send_request_perf(self, user_message, system_message=None, ignore_history=False, temperature=0, model=None,
                          write_to_file=False,
                          append=False,
                          **kwargs
                          ):
        """
        Sends a request and returns a simplified tuple of performance metrics.
        Returns: (runtime, tokens_per_second, response_message)
        """
        logger.info(f"-- GPT Request started. Used model: {model} --")
        response_msg, prompt_tokens, completion_tokens, reasoning_tokens, runtime = self.call_client(
                user_message,
                system_message=system_message,
                ignore_history=ignore_history,
                temperature=temperature,
                model=model,
                write_to_file=write_to_file,
                append=append,
                **kwargs
                )
        output_tokens = (completion_tokens if completion_tokens is not None else 0) + (
                reasoning_tokens if reasoning_tokens is not None else 0)
        tps = output_tokens / runtime if runtime > 0 else 0
        return runtime, tps, response_msg

    @abstractmethod
    def call_client(self, user_message, system_message=None, history=None, temperature=0, write_to_file=False,
                    model=None, **kwargs
                    ):
        # to be implemented by subclasses, must handle history or stateful connections
        pass
