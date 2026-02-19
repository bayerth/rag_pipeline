import json
from unittest.mock import patch, MagicMock
from src.connectors.lmstudio_client import LMStudioClient


def test_lmstudio_client():
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
            "choices": [
                    {
                            "message": {
                                    "content": "This is a mock response."
                                    }
                            }
                    ],
            "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 5
                    }
            }

    integrations = [{"type": "ephemeral_mcp", "server_label": "test"}]

    with patch('requests.post', return_value=mock_response) as mock_post:
        client = LMStudioClient(model="test-model", integrations=integrations)

        # First call
        response, p_tokens, c_tokens, r_tokens, runtime = client.send_request("Hello")

        assert response == "This is a mock response."
        assert p_tokens == 10
        assert c_tokens == 5

        # Check call arguments
        args, kwargs = mock_post.call_args
        payload = kwargs['json']

        assert payload['model'] == "test-model"
        assert payload['input'] == [{"type": "text", "content": "Hello"}]
        assert payload['integrations'] == integrations

        # Second call to check history
        client.send_request("How are you?")

        args, kwargs = mock_post.call_args
        payload = kwargs['json']

        # History should include previous user message and assistant response
        assert len(payload['input']) == 3
        assert payload['input'][0] == {"type": "text", "content": "Hello"}
        assert payload['input'][1] == {"type": "text", "content": "This is a mock response."}
        assert payload['input'][2] == {"type": "text", "content": "How are you?"}

        print("Test passed!")


if __name__ == "__main__":
    test_lmstudio_client()
