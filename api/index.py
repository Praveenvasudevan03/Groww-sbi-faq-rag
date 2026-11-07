from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field


app = FastAPI(
    title="Groww SBI Mutual Fund FAQ API",
    description="Facts-only SBI Mutual Fund FAQ Assistant",
    version="1.0.0"
)

PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"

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


# Serve the local Groww logo
@app.get("/groww-logo.webp")
def groww_logo():
    logo_file = PUBLIC_DIR / "groww-logo.webp"

    if not logo_file.is_file():
        raise HTTPException(
            status_code=404,
            detail="Groww logo file not found."
        )

    return FileResponse(
        path=logo_file,
        media_type="image/webp"
    )


# Serve the frontend homepage
@app.get("/")
def home():
    html_file = PUBLIC_DIR / "index.html"

    if not html_file.is_file():
        raise HTTPException(
            status_code=404,
            detail="Homepage file not found."
        )

    return FileResponse(
        path=html_file,
        media_type="text/html"
    )


# Backend health check
@app.get("/api/health")
def health():
    return {"status": "healthy"}


# Chat endpoint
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
        # Do not expose credentials or internal errors.
        raise HTTPException(
            status_code=500,
            detail="Sorry, I couldn't process your question right now."
        )