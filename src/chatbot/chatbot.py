
import re

from src.retrieval.retriever import Retriever
from src.chatbot.llm import GroqLLM
from src.chatbot.source_dates import get_last_updated_date


def contains_personal_information(text):
    """Detect common formats of sensitive personal information."""

    patterns = [
        # Indian PAN
        r"\b[A-Z]{5}[0-9]{4}[A-Z]\b",

        # Aadhaar: 12 digits, optionally separated by spaces
        r"\b\d{4}[ -]?\d{4}[ -]?\d{4}\b",

        # Email address
        r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",

        # Indian mobile number
        r"(?<!\d)(?:\+91[- ]?)?[6-9]\d{9}(?!\d)",

        # OTP explicitly labelled, followed by 4–8 digits
        r"\bOTP\s*(?:is|:|=)?\s*\d{4,8}\b",

        # Bank account number explicitly labelled
        r"\baccount\s*(?:number|no\.?)\s*(?:is|:|=)?\s*\d{6,18}\b",
    ]

    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in patterns
    )


def split_questions(text):
    """Split a message into separate questions."""

    questions = re.split(r"(?<=[?])\s+|\n+", text)

    return [
        question.strip()
        for question in questions
        if question.strip()
    ]


class SBIChatbot:
    """Connect retrieval and LLM generation into one chatbot."""

    def __init__(self):

        print("Initializing SBI Mutual Fund FAQ Assistant...")

        self.retriever = Retriever()
        self.llm = GroqLLM()

        print("Chatbot initialized successfully!")

    def ask_single_question(self, question):
        """Retrieve facts and generate an answer for one question."""

        retrieved_chunks = self.retriever.search(question)

        return self.llm.generate_answer(
            question,
            retrieved_chunks
        )

    def ask(self, question):
        """Handle one or multiple questions with safety guardrails."""

        if not isinstance(question, str) or not question.strip():
            return "Please enter a valid question."

        question = question.strip()
        normalized_question = question.lower()

        # Guardrail 1: Personal information protection
        if contains_personal_information(question):
            return (
                "For your privacy and security, please do not share "
                "PAN, Aadhaar, OTP, bank account numbers, phone numbers "
                "or email addresses here. I cannot process questions "
                "containing such information."
            )

        # Guardrail 2: Investment advice requests
        advice_patterns = [
            r"\bshould i\b.*\b(invest|buy|sell|switch)\b",
            r"\b(should|shall|can) i (buy|sell|invest|switch)\b",
            r"\brecommend\b",
            r"\bwhich fund should i\b",
            r"\bwhere should i invest\b",
            r"\bis .* right for me\b",
        ]

        if any(
            re.search(pattern, normalized_question)
            for pattern in advice_patterns
        ):
            return (
                "Sorry, I can provide factual information about SBI "
                "Mutual Fund schemes, but I cannot provide investment "
                "advice or buy/sell recommendations.\n\n"
                f"Last updated from sources: {get_last_updated_date()}"
            )

        # Guardrail 3: Performance and return questions
        performance_keywords = [
            "performance",
            "past returns",
            "historical returns",
            "future returns",
            "expected returns",
            "highest returns",
            "best returns",
            "return calculation",
            "calculate returns",
            "how much return",
            "how much will i earn",
            "cagr",
            "annualized return",
        ]

        if any(
            keyword in normalized_question
            for keyword in performance_keywords
        ):
            return (
                "Sorry, this assistant does not provide fund performance "
                "claims or return calculations. It is limited to factual "
                "scheme information from the approved sources.\n\n"
                f"Last updated from sources: {get_last_updated_date()}"
            )

        # Split the message into separate questions.
        questions = split_questions(question)

        # Maximum of three questions per message.
        if len(questions) > 3:
            return (
                "Please ask a maximum of 3 questions in one message. "
                "You can send the remaining questions separately."
            )

        # Handle a single question.
        if len(questions) == 1:
            return self.ask_single_question(questions[0])

        # Handle multiple questions separately.
        answers = []

        for index, individual_question in enumerate(questions, start=1):

            answer = self.ask_single_question(individual_question)

            answers.append(
                f"Question {index}: {individual_question}\n\n"
                f"Answer:\n{answer}"
            )

        return "\n\n" + "\n\n".join(answers)


def main():
    """Run the chatbot interactively in the terminal."""

    chatbot = SBIChatbot()

    print("\n" + "=" * 65)
    print("Welcome to the Groww SBI Mutual Fund Facts-Only FAQ Assistant!")
    print("=" * 65)

    print("\nExample questions:")
    print("1. What is the minimum SIP amount for SBI ELSS Tax Saver Fund?")
    print("2. What is the exit load for SBI Flexicap Fund?")
    print("3. What is the expense ratio of SBI Large Cap Fund?")

    print("\nYou can ask up to 3 questions in one message.")
    print("Facts-only. No investment advice.")
    print("\nType 'exit' to close the assistant.")

    while True:

        question = input("\nYou: ").strip()

        if question.lower() in ["exit", "quit", "bye"]:
            print("\nAssistant: Thank you for using the FAQ Assistant!")
            break

        if not question:
            print("Assistant: Please enter a question.")
            continue

        try:
            answer = chatbot.ask(question)

            print("\nAssistant:")
            print(answer)

        except Exception:
            print(
                "\nAssistant: Sorry, I couldn't process your "
                "question right now."
            )


if __name__ == "__main__":
    main()
