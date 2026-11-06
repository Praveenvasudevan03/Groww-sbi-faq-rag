
import streamlit as st

from src.chatbot.chatbot import (
    SBIChatbot,
    contains_personal_information
)


# Page configuration
st.set_page_config(
    page_title="Groww SBI Mutual Fund FAQ Assistant",
    page_icon="🌱",
    layout="centered"
)


# Initialize the chatbot once per user session.
@st.cache_resource
def load_chatbot():
    return SBIChatbot()


# Application heading
st.title("🌱 Groww SBI Mutual Fund FAQ Assistant")

st.write(
    "Welcome! Ask factual questions about SBI Mutual Fund schemes."
)

st.info("Facts-only. No investment advice.")


# Example questions
st.subheader("Example questions")

example_questions = [
    "What is the minimum SIP amount for SBI ELSS Tax Saver Fund?",
    "What is the exit load for SBI Flexicap Fund?",
    "What is the expense ratio of SBI Large Cap Fund?",
]

for question in example_questions:
    if st.button(question, use_container_width=True):
        st.session_state["selected_question"] = question


# Store chat history.
if "messages" not in st.session_state:
    st.session_state["messages"] = []


# Display previous messages.
for message in st.session_state["messages"]:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# Chat input.
user_question = st.chat_input(
    "Ask a factual question about an SBI mutual fund..."
)


# Use an example question when selected.
if "selected_question" in st.session_state:
    user_question = st.session_state.pop("selected_question")


# Process the user's question.
if user_question:

    # Check for sensitive information BEFORE storing or displaying it.
    if contains_personal_information(user_question):

        privacy_warning = (
            "For your privacy, please don't enter PAN, Aadhaar, "
            "bank account numbers, OTPs, email addresses, or phone numbers. "
            "Your question was not added to the chat history. "
            "Please try again without personal information."
        )

        # Store only the generic warning, never the original question.
        st.session_state["messages"].append({
            "role": "assistant",
            "content": privacy_warning
        })

        with st.chat_message("assistant"):
            st.warning(privacy_warning)

    else:

        # Display and store only questions that pass the privacy check.
        st.session_state["messages"].append({
            "role": "user",
            "content": user_question
        })

        with st.chat_message("user"):
            st.markdown(user_question)

        # Generate chatbot answer.
        with st.chat_message("assistant"):

            with st.spinner(
                "Finding information in approved sources..."
            ):

                try:
                    chatbot = load_chatbot()
                    answer = chatbot.ask(user_question)

                    st.markdown(answer)

                except Exception:
                    answer = (
                        "Sorry, I couldn't process your question right now. "
                        "Please try again later."
                    )

                    st.error(answer)

        # Save assistant response.
        st.session_state["messages"].append({
            "role": "assistant",
            "content": answer
        })


# Footer
st.divider()

st.caption(
    "Information is retrieved from the approved Groww SBI Mutual Fund pages."
)

st.caption("Facts-only. No investment advice.")
