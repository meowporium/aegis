import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.agent import CommanderConversation, CommanderMessage
from app.models.threat import Threat
from app.rag.service import rag_service
from app.schemas.agent import ChatMessageIn, ChatMessageOut
from app.services.llm import llm_client

router = APIRouter()

CHAT_SYSTEM_PROMPT = """You are Commander, the conversational interface of AEGIS, an
autonomous cyber-defense platform. Analysts ask you about threats, MITRE ATT&CK
techniques, and recommended containment actions. Answer only from the provided
context. If the context doesn't contain the answer, say you don't have enough
evidence rather than guessing."""


@router.post("", response_model=ChatMessageOut)
async def send_message(payload: ChatMessageIn, db: AsyncSession = Depends(get_db)):
    conversation = await _get_or_create_conversation(db, payload)

    user_msg = CommanderMessage(conversation_id=conversation.id, role="user", content=payload.message)
    db.add(user_msg)

    context_block, citations = await _build_context(db, payload)
    prompt = f"Context:\n{context_block}\n\nAnalyst question: {payload.message}"

    try:
        answer = await llm_client.complete(CHAT_SYSTEM_PROMPT, prompt)
    except Exception as exc:  # noqa: BLE001
        answer = (
            "I couldn't reach the local LLM (Ollama) to compose a full answer. "
            f"Here's the relevant evidence I found instead:\n\n{context_block}\n\n(error: {exc})"
        )

    assistant_msg = CommanderMessage(
        conversation_id=conversation.id, role="assistant", content=answer, citations=citations
    )
    db.add(assistant_msg)
    await db.commit()
    await db.refresh(assistant_msg)
    return assistant_msg


async def _get_or_create_conversation(db: AsyncSession, payload: ChatMessageIn) -> CommanderConversation:
    if payload.conversation_id:
        conversation = await db.get(CommanderConversation, payload.conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return conversation

    conversation = CommanderConversation(
        title=payload.message[:80], threat_id=payload.threat_id
    )
    db.add(conversation)
    await db.flush()
    return conversation


async def _build_context(db: AsyncSession, payload: ChatMessageIn) -> tuple[str, list[dict]]:
    parts: list[str] = []
    citations: list[dict] = []

    if payload.threat_id:
        threat = await db.get(Threat, payload.threat_id)
        if threat:
            parts.append(f"Threat: {threat.title}\nSummary: {threat.summary}\nRisk score: {threat.risk_score}")

    hits = rag_service.search(payload.message, top_k=3, source_filter="mitre_attack")
    for h in hits:
        parts.append(f"[{h.metadata.get('technique_id')}] {h.text}")
        citations.append(
            {"technique_id": h.metadata.get("technique_id"), "source": "mitre_attack", "score": h.score}
        )

    return "\n\n".join(parts) or "No additional evidence found.", citations


@router.get("/{conversation_id}/messages", response_model=list[ChatMessageOut])
async def get_messages(conversation_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    query = (
        select(CommanderMessage)
        .where(CommanderMessage.conversation_id == conversation_id)
        .order_by(CommanderMessage.created_at)
    )
    result = await db.execute(query)
    return result.scalars().all()
