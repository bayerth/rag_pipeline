import requests
import os
from abc import ABC, abstractmethod
from dotenv import load_dotenv

load_dotenv()


class WolframAPI(ABC):
    """
    Base class for Wolfram Alpha API interactions.
    """

    def __init__(self, app_id: str = None, app_name: str = None):
        self.app_id = app_id
        if self.app_id is None:
            if app_name:
                self.app_id = os.getenv(app_name)
                if self.app_id is None:
                    self.app_id = os.getenv(f"WOLFRAM_{app_name}")

        self.base_url = "http://api.wolframalpha.com/v1/"

    @abstractmethod
    def execute_query(self, query: str):
        """
        Abstract method to execute a query against Wolfram Alpha.
        """
        pass


class SimpleSearch(WolframAPI):
    """
    Performs requests against the Wolfram Alpha Simple API.
    The Simple API returns an image (typically) or text response for a query.
    """

    def __init__(self, app_id: str = None, app_name: str = None):
        super().__init__(app_id, app_name)
        if self.app_id is None and app_name is None:
            self.app_id = os.getenv("WOLFRAM_SIMPLE_SEARCH")
        self.resource = "simple"

    def execute_query(self, query: str):
        """
        Executes a query using the Wolfram Alpha Simple API.
        URL format: http://api.wolframalpha.com/v1/simple?appid={app_id}&i={query}
        """
        params = {
                "appid": self.app_id,
                "i": query
                }
        url = f"{self.base_url}{self.resource}"

        response = requests.get(url, params=params)
        response.raise_for_status()

        return response.content


class LLMSearch(WolframAPI):
    """
    Performs requests against the Wolfram Alpha LLM API.
    The LLM API returns a text response optimized for LLMs.
    """

    def __init__(self, app_id: str = None, app_name: str = None):
        super().__init__(app_id, app_name)
        if self.app_id is None and app_name is None:
            self.app_id = os.getenv("WOLFRAM_LLM_SEARCH")
        self.resource = "llm-api"
        # The LLM API uses a different base URL than the other v1 APIs

    def execute_query(self, query: str):
        """
        Executes a query using the Wolfram Alpha LLM API.
        URL format: https://www.wolframalpha.com/api/v1/llm-api?input={query}&appid={appid}
        """
        params = {
                "appid": self.app_id,
                "input": query
                }
        url = f"{self.base_url}{self.resource}"

        response = requests.get(url, params=params)
        response.raise_for_status()

        return response.text
