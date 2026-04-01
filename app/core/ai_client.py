from openai import AsyncOpenAI
from app.core.secrets import OPENAI_API_KEY

client = AsyncOpenAI(api_key=OPENAI_API_KEY)

async def generate_ai_response(prompt: str):
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are an enterprise AI assistant."},
            {"role": "user", "content": prompt}
        ]
    )
    return response.choices[0].message.content