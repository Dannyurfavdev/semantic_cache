from openai import OpenAI
from django.conf import settings

_client = OpenAI(api_key=settings.OPENAI_API_KEY)


def call_llm(prompt: str) -> str:
    """Call the LLM and return its text response."""
    response = _client.chat.completions.create(
        model="gpt-4o-mini",   # cheap and fast; swap for any model
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content