import os
import voyageai
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("VOYAGE_API_KEY")

if not api_key:
    raise ValueError("VOYAGE_API_KEY is missing")

client = voyageai.Client(api_key=api_key)

result = client.embed(
    texts=["What is the minimum SIP amount for SBI ELSS Tax Saver Fund?"],
    model="voyage-4-lite",
    input_type="query"
)

vector = result.embeddings[0]

print("Embedding generated successfully")
print("Vector dimensions:", len(vector))
print("First 5 values:", vector[:5])
