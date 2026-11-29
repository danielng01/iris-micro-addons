# /// script
# requires-python = ">=3.11"
# dependencies = ["ollama"]
# ///

from ollama import chat


def get_weather(city: str) -> str:
    """Get the current weather for a city.

    Args:
        city: The name of the city.
    """
    return f'{city}: 22°C, sunny (test data)'


prompt = 'Call get_weather for Paris.'
print('Prompt:', prompt)

response = chat(
    model='gemma4:e4b',
    messages=[
        {
            'role': 'system',
            'content': 'You are a model that can do function calling with the following functions',
        },
        {'role': 'user', 'content': prompt},
    ],
    tools=[get_weather],
    options={'temperature': 0},
)

print(response.model_dump_json(indent=2))

for call in response.message.tool_calls or []:
    if call.function.name == 'get_weather':
        print('Result:', get_weather(**call.function.arguments))
