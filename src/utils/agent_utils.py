import time
from typing import Any, Dict, List


def print_agent_run_result(result: Any, print_messages: bool = False):
    """
    Prints the result of a smolagents CodeAgent run, including timing and tokens.
    
    Args:
        result: The result object returned by agent.run()
        print_messages: Whether to print a formatted output of the messages
    """
    print("=== Agent Run Result ===")
    print(f"State: {getattr(result, 'state', 'N/A')}")
    print(f"Output: {getattr(result, 'output', 'N/A')}")
    print("-" * 20)

    # Token usage
    if hasattr(result, 'token_usage') and result.token_usage:
        usage = result.token_usage
        # usage can be a dict or an object
        if isinstance(usage, dict):
            prompt_tokens = usage.get('prompt_tokens', 0)
            completion_tokens = usage.get('completion_tokens', 0)
            total_tokens = usage.get('total_tokens', 0)
        else:
            prompt_tokens = getattr(usage, 'input_tokens', 0)
            completion_tokens = getattr(usage, 'output_tokens', 0)
            total_tokens = getattr(usage, 'total_tokens', 0)

        print("Token Usage:")
        print(f"  Prompt tokens: {prompt_tokens}")
        print(f"  Completion tokens: {completion_tokens}")
        print(f"  Total tokens: {total_tokens}")
    else:
        print("Token Usage: N/A")

    # Timing from steps
    total_duration = 0
    if hasattr(result, 'steps') and result.steps:
        for step in result.steps:
            if isinstance(step, dict) and 'timing' in step:
                total_duration += step['timing'].get('duration', 0)
            elif hasattr(step, 'timing') and step.timing:
                total_duration += getattr(step.timing, 'duration', 0)

    print(f"Total Duration: {total_duration:.2f}s")
    print("-" * 20)

    # Formatted output of messages
    if print_messages and hasattr(result, 'steps') and result.steps:
        print("Messages:")
        for i, step in enumerate(result.steps):
            print(f"\nStep {i + 1}:")
            messages = []
            if isinstance(step, dict):
                messages = step.get('model_input_messages', [])
            elif hasattr(step, 'model_input_messages'):
                messages = step.model_input_messages

            for msg in messages:
                role = ""
                content = ""
                if isinstance(msg, dict):
                    role = msg.get('role', 'unknown')
                    content = msg.get('content', '')
                else:
                    role = getattr(msg, 'role', 'unknown')
                    content = getattr(msg, 'content', '')

                # Handle MessageRole enum if it's there
                if hasattr(role, 'value'):
                    role = role.value

                print(f"  [{role}]")
                if isinstance(content, list):
                    for item in content:
                        if isinstance(item, dict) and 'text' in item:
                            print(f"    {item['text']}")
                        elif hasattr(item, 'text'):
                            print(f"    {item.text}")
                        else:
                            print(f"    {item}")
                else:
                    print(f"    {content}")
    print("=" * 24)
