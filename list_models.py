import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

models = client.models.list()

print("\nAVAILABLE GEMINI MODELS")
print("-" * 50)

for model in models:
    print(model.name)