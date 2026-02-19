from src.connectors.lmstudio_client import LMStudioClient
import logging


def test_mac_studio_connection():
    # Model name from the notebook example
    model_name = "qwen/qwen3-4b-2507"

    # We might not be able to actually reach it from this environment if it's a local network
    # But we can at least check if the client initializes correctly and tries to call.

    print(f"Testing LMStudioClient with model: {model_name}")
    client = LMStudioClient(model=model_name)

    print("Sending a test request (this might fail if Mac Studio is not reachable)...")
    try:
        response, prompt_tokens, completion_tokens, reasoning_tokens, runtime = client.send_request(
                "Hello, identify yourself."
                )
        print(f"Response: {response}")
        print(f"Tokens: prompt={prompt_tokens}, completion={completion_tokens}")
        print(f"Runtime: {runtime:.2f}s")
    except Exception as e:
        print(f"Request failed as expected if Mac Studio is not reachable: {e}")


if __name__ == "__main__":
    # Set logging to INFO to see the initialization message
    logging.basicConfig(level=logging.INFO)
    test_mac_studio_connection()
