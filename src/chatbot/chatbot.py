
from src.retrieval.retriever import Retriever
from src.chatbot.llm import GroqLLM


class SBIChatbot:
    """Connect retrieval and LLM generation into one chatbot."""

    def __init__(self):

        print("Initializing SBI Mutual Fund FAQ Assistant...")

        # Initialize the retrieval component.
        self.retriever = Retriever()

        # Initialize the Groq LLM component.
        self.llm = GroqLLM()

        print("Chatbot initialized successfully!")

    def ask(self, question):
        """Retrieve relevant facts and generate an answer."""

        if not isinstance(question, str) or not question.strip():
            return "Please enter a valid question."

        question = question.strip()

        # Retrieve relevant information from ChromaDB.
        retrieved_chunks = self.retriever.search(question)

        if not retrieved_chunks:
            return (
                "I couldn't find sufficient information in the "
                "approved sources to answer that question."
            )

        # Generate an answer using the retrieved information.
        answer = self.llm.generate_answer(
            question,
            retrieved_chunks
        )

        return answer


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

    print("\nFacts-only. No investment advice.")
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

        except Exception as error:
            print(
                "\nAssistant: Sorry, I couldn't process your "
                "question right now."
            )
            print(f"Technical details: {error}")


if __name__ == "__main__":
    main()
