from fastapi import APIRouter, HTTPException
from typing import List
import uuid
from datetime import datetime
import logging

from models import (
    ChatInvestigateRequest,
    ChatMessage,
    ChatHistoryResponse,
    ChatSession
)
from cerebras_client import CerebrasAIClient
from server import db

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])

# Initialize Cerebras client
cerebras_client = CerebrasAIClient()

@router.post("/investigate", response_model=ChatMessage)
async def investigate(request: ChatInvestigateRequest):
    """Process investigation query using Cerebras AI"""
    try:
        # Generate or use existing session_id
        session_id = request.session_id or str(uuid.uuid4())
        
        # Create or update session
        session_exists = await db.chat_sessions.find_one({"session_id": session_id})
        if not session_exists:
            session = ChatSession(
                session_id=session_id,
                investigation_type=request.investigation_type
            )
            await db.chat_sessions.insert_one(session.dict())
        else:
            await db.chat_sessions.update_one(
                {"session_id": session_id},
                {"$set": {"updated_at": datetime.utcnow()}}
            )
        
        # Save user message
        user_message = ChatMessage(
            session_id=session_id,
            role="user",
            content=request.message
        )
        await db.chat_messages.insert_one(user_message.dict())
        
        # Get conversation history
        history = await db.chat_messages.find(
            {"session_id": session_id}
        ).sort("timestamp", 1).to_list(50)
        
        # Format for Cerebras
        messages = [
            {"role": msg["role"], "content": msg["content"]}
            for msg in history
        ]
        
        # Generate AI response
        ai_response_content = await cerebras_client.generate_response(
            messages,
            request.investigation_type
        )
        
        # Calculate risk score (mock for now)
        risk_score = 5.0  # Default medium risk
        if "high risk" in ai_response_content.lower() or "malicious" in ai_response_content.lower():
            risk_score = 8.0
        elif "low risk" in ai_response_content.lower() or "clean" in ai_response_content.lower():
            risk_score = 2.0
        
        # Save AI response
        ai_message = ChatMessage(
            session_id=session_id,
            role="assistant",
            content=ai_response_content,
            metadata={
                "risk_score": risk_score,
                "investigation_type": request.investigation_type
            }
        )
        await db.chat_messages.insert_one(ai_message.dict())
        
        return ai_message
    
    except Exception as e:
        logger.error(f"Error in investigate endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/history/{session_id}", response_model=ChatHistoryResponse)
async def get_chat_history(session_id: str):
    """Retrieve chat history for a session"""
    try:
        messages = await db.chat_messages.find(
            {"session_id": session_id}
        ).sort("timestamp", 1).to_list(1000)
        
        if not messages:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return ChatHistoryResponse(
            session_id=session_id,
            messages=[ChatMessage(**msg) for msg in messages]
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving chat history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/new-session")
async def create_new_session():
    """Create a new chat session"""
    try:
        session = ChatSession()
        await db.chat_sessions.insert_one(session.dict())
        return {"session_id": session.session_id}
    except Exception as e:
        logger.error(f"Error creating new session: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))