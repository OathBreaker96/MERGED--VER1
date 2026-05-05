import asyncio
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from auth import get_current_user
from config import PORT
from db import (
    add_message,
    create_conversation,
    get_all_messages,
    get_conversation,
    get_recent_messages,
    init_db,
    list_conversations,
    delete_conversation as db_delete_conversation,
)
from llm import chat as llm_chat
from user_context import fetch_user_context, format_context_for_prompt

app = FastAPI(title="tij-ai", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://.*",  # allow any http(s) origin (e.g. localhost, 127.0.0.1, docker)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


class ChatRequest(BaseModel):
    message: str
    conversation_id: int | None = None


class ChatResponse(BaseModel):
    reply: str
    conversation_id: int
    message_id: int
    user: dict[str, Any] | None = None


class ConversationItem(BaseModel):
    id: int
    updated_at: str
    preview: str


class MessageItem(BaseModel):
    id: int
    role: str
    content: str
    created_at: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/conversations", response_model=list[ConversationItem])
async def get_conversations(
    user: dict[str, Any] = Depends(get_current_user),
):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")
    items = list_conversations(user_id)
    return [ConversationItem(**x) for x in items]


@app.get("/conversations/{conversation_id}/messages", response_model=list[MessageItem])
async def get_conversation_messages(
    conversation_id: int,
    user: dict[str, Any] = Depends(get_current_user),
):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")
    if get_conversation(conversation_id, user_id) is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages = get_all_messages(conversation_id)
    return [MessageItem(**m) for m in messages]


@app.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    user: dict[str, Any] = Depends(get_current_user),
):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")
    if not db_delete_conversation(conversation_id, user_id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"ok": True}


@app.post("/chat", response_model=ChatResponse)
async def post_chat(
    request: Request,
    body: ChatRequest,
    user: dict[str, Any] = Depends(get_current_user),
):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")

    auth_header = request.headers.get("Authorization")
    ctx = await fetch_user_context(auth_header)
    context_text = format_context_for_prompt(ctx)

    if body.conversation_id is not None:
        conv = get_conversation(body.conversation_id, user_id)
        if conv is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
        conversation_id = body.conversation_id
    else:
        conversation_id = create_conversation(user_id)

    history = get_recent_messages(conversation_id, limit=20)
    auth_header = request.headers.get("Authorization")
    try:
        reply = await asyncio.to_thread(
            llm_chat,
            user,
            body.message,
            user_context_text=context_text,
            history=history,
            auth_header=auth_header,
        )
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        if "ResourceExhausted" in type(e).__name__ or "429" in str(e):
            raise HTTPException(
                status_code=503,
                detail="AI quota exceeded. Please try again in a minute.",
            )
        raise HTTPException(status_code=500, detail=str(e))

    add_message(conversation_id, "user", body.message)
    message_id = add_message(conversation_id, "assistant", reply)

    return ChatResponse(
        reply=reply,
        conversation_id=conversation_id,
        message_id=message_id,
        user=user,
    )


def run():
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=PORT,
        reload=False,
    )


if __name__ == "__main__":
    run()
