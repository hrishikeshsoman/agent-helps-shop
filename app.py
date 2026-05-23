"""FastAPI entry point — /api/* routes only. Frontend is served by Vite."""

import uvicorn
from fastapi import FastAPI, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent import process_message
from database import clear_cart, get_cart, get_cart_count, init_db

app = FastAPI(title="Shop Assistant API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:4173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.post("/api/chat")
def chat(req: ChatRequest, x_session_id: str = Header(default="anonymous")):
    text = req.message.strip()
    if not text:
        return {"error": "Empty message"}
    response = process_message(x_session_id, text)
    response["cart_count"] = get_cart_count(x_session_id)
    return response


@app.get("/api/cart")
def view_cart(x_session_id: str = Header(default="anonymous")):
    return get_cart(x_session_id)


@app.post("/api/cart/clear")
def cart_clear(x_session_id: str = Header(default="anonymous")):
    clear_cart(x_session_id)
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
