
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(
    title="Groww SBI Mutual Fund FAQ API",
    description="Facts-only SBI Mutual Fund FAQ Assistant",
    version="1.0.0"
)

chatbot = None


def get_chatbot():
    global chatbot

    if chatbot is None:
        from src.chatbot.chatbot import SBIChatbot
        chatbot = SBIChatbot()

    return chatbot


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


class ChatResponse(BaseModel):
    answer: str


@app.get("/")
def home():
    return {
        "message": "Groww SBI Mutual Fund FAQ API is running",
        "status": "success"
    }


@app.get("/api/health")
def health():
    return {"status": "healthy"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid question."
        )

    try:
        bot = get_chatbot()
        answer = bot.ask(question)
        return ChatResponse(answer=answer)

    except Exception:
        # Avoid exposing credentials or internal errors to users.
        raise HTTPException(
            status_code=500,
            detail="Sorry, I couldn't process your question right now."
        )
