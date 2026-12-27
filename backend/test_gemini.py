from dotenv import dotenv_values
from google import genai

key = dotenv_values(".env").get("GEMINI_API_KEY")

client = genai.Client(api_key=key)

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="Reply with exactly: Gemini is working!"
)

print(response.text)