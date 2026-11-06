
import os
from pathlib import Path

import yaml
from dotenv import load_dotenv
from groq import Groq

from src.chatbot.source_dates import get_last_updated_date


# Locate the main project directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Load environment variables from the project root
load_dotenv(PROJECT_ROOT / ".env")


def load_config():
    """Load project configuration."""

    config_path = PROJECT_ROOT / "config" / "config.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


class GroqLLM:
    """Generate facts-only answers using the Groq API."""

    def __init__(self):

        config = load_config()
        llm_config = config["llm"]

        self.model_name = llm_config["model"]

        api_key_env = llm_config.get(
            "api_key_env",
            "GROQ_API_KEY"
        )

        api_key = os.getenv(api_key_env)

        if not api_key:
            raise ValueError(
                f"Missing API key. Please set {api_key_env} in your .env file."
            )

        self.client = Groq(api_key=api_key)

        print(f"Groq LLM initialized with model: {self.model_name}")

    def generate_answer(self, question, retrieved_chunks):
        """Generate an answer using only the retrieved source information."""

        if not isinstance(question, str) or not question.strip():
            raise ValueError("Please provide a valid question.")

        if not retrieved_chunks:
            answer = (
                "I couldn't find sufficient information in the approved "
                "sources to answer that question."
            )
            last_updated = get_last_updated_date()
            return (
                f"{answer}\n\n"
                f"Last updated from sources: {last_updated}"
            )

        context_parts = []

        for index, chunk in enumerate(retrieved_chunks, start=1):

            context_parts.append(
                f"""
Fact {index}
Scheme: {chunk.get('scheme', '')}
Fact type: {chunk.get('fact_type', '')}
Information: {chunk.get('content', '')}
Source URL: {chunk.get('source_url', '')}
"""
            )

        context = "\n".join(context_parts)

        system_prompt = """
You are the Groww SBI Mutual Fund Facts-Only FAQ Assistant.

Your job is to answer factual questions about SBI mutual fund schemes.

STRICT RULES:

1. Use ONLY the information provided in the retrieved context.
2. Do not use outside knowledge or make assumptions.
3. Never invent figures, dates, scheme details or source links.
4. If the context does not contain the requested information, clearly say
   that the information was not found in the approved sources.
5. Every factual answer must include exactly one relevant source link
   from the supplied context.
6. Keep answers within a maximum of 3 sentences.
7. Answer in clear, simple and polite language.
8. Do not provide investment advice or recommendations.
9. If asked whether someone should buy, sell or invest in a scheme,
   politely refuse and explain that this assistant provides facts only.
10. Never request or repeat PAN, Aadhaar, account numbers, OTPs,
    phone numbers or email addresses.
11. Do not provide performance claims or return calculations.
12. Do not claim that a fact is current unless the supplied context
    supports that statement.

The assistant is facts-only and does not provide investment advice.
"""

        user_prompt = f"""
Question:
{question}

Retrieved information:
{context}

Answer the question using only the retrieved information.
Include one relevant source link for every factual answer.
"""

        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            temperature=0.1,
            max_tokens=300
        )

        answer = response.choices[0].message.content.strip()
        last_updated = get_last_updated_date()

        return (
            f"{answer}\n\n"
            f"Last updated from sources: {last_updated}"
        )


def main():
    """Run a basic Groq integration test."""

    llm = GroqLLM()

    test_question = (
        "What is the minimum SIP amount for "
        "SBI ELSS Tax Saver Fund?"
    )

    sample_chunks = [
        {
            "scheme": "SBI ELSS Tax Saver Fund Direct Growth",
            "fact_type": "minimum_investments",
            "content": (
                "Minimum SIP investment is ₹500. "
                "Minimum first investment is ₹500. "
                "Minimum second investment is ₹500."
            ),
            "source_url": (
                "https://groww.in/mutual-funds/"
                "sbi-elss-tax-saver-fund-direct-growth"
            )
        }
    ]

    answer = llm.generate_answer(
        test_question,
        sample_chunks
    )

    print("\nQuestion:", test_question)
    print("\nGenerated answer:\n")
    print(answer)


if __name__ == "__main__":
    main()
