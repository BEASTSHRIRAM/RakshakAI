from fastapi import APIRouter, HTTPException
from typing import List
import uuid
from datetime import datetime
import logging
import sys
from pathlib import Path

from models import (
    ChatInvestigateRequest,
    ChatMessage,
    ChatHistoryResponse,
    ChatSession
)
from cerebras_client import CerebrasAIClient
from database import db

# Setup logger FIRST
logger = logging.getLogger(__name__)

# Add backend directory to path
backend_dir = Path(__file__).parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

# Import phishing detector
phishing_detector = None
try:
    logger.info("Attempting to import phishing_detector...")
    from phishing_detector import detector as phishing_detector
    logger.info(f"✅ Phishing detector imported successfully: {type(phishing_detector)}")
except ImportError as e:
    logger.error(f"❌ ImportError loading phishing detector: {e}", exc_info=True)
except Exception as e:
    logger.error(f"❌ Error loading phishing detector: {e}", exc_info=True)

def get_detector():
    """Get detector instance"""
    return phishing_detector
router = APIRouter(prefix="/chat", tags=["chat"])

# Initialize Cerebras client
cerebras_client = CerebrasAIClient()

@router.post("/investigate", response_model=ChatMessage)
async def investigate(request: ChatInvestigateRequest):
    """Process investigation query using Cerebras AI or URL scan"""
    try:
        import re
        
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
        
        # Check if message is a URL
        url_pattern = r'https?://[^\s]+'
        url_match = re.search(url_pattern, request.message)
        
        if url_match and request.investigation_type == "url_scan":
            # Use URL scan with phishing detector
            try:
                from url_feature_extractor import URLFeatureExtractor
                
                url = url_match.group(0)
                logger.info(f"🔍 Scanning URL: {url}")
                
                # Get detector instance
                phishing_detector = get_detector()
                
                if phishing_detector:
                    extractor = URLFeatureExtractor()
                    features = extractor.extract_features(url)
                    logger.info(f"✅ Features extracted: {len(features)} features")
                    
                    if features:
                        result = phishing_detector.predict_url(features, url_text=url)
                        logger.info(f"✅ Prediction result: {result.get('is_phishing')}")
                        
                        # Format as AI response
                        ai_response_content = f"""🔍 URL SCAN ANALYSIS

Website: {url}

📊 Detection Results:
• Phishing Risk: {'HIGH RISK ⚠️' if result.get('is_phishing') else 'SAFE ✅'}
• Risk Score: {result.get('phishing_score', 0)}/100
• Threat Type: {result.get('threat_type', 'unknown').upper()}
• Confidence: {result.get('confidence', 0)*100:.1f}%

🚨 Suspicious Elements:
"""
                        if result.get('suspicious_elements'):
                            for elem in result['suspicious_elements']:
                                ai_response_content += f"\n• [{elem['severity'].upper()}] {elem['type']}: {elem['description']}"
                        else:
                            ai_response_content += "\nNo suspicious elements detected"
                        
                        ai_response_content += f"\n\n💡 Recommendation:\n{result.get('recommendation', 'Exercise caution')}"
                        ai_response_content += f"\n\n⏱️ Analysis Time: {result.get('inference_time_ms', 0)}ms"
                    else:
                        ai_response_content = "Failed to extract features from URL"
                else:
                    ai_response_content = "Phishing detector not available. Please check server logs."
                    logger.error("Phishing detector is None")
            except Exception as e:
                logger.error(f"URL scan error: {str(e)}", exc_info=True)
                ai_response_content = f"Error analyzing URL: {str(e)}"
        else:
            # Use Cerebras AI for general investigation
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
        
        # Calculate risk score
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

@router.post("/detect-phishing")
async def detect_phishing(request: ChatInvestigateRequest):
    """Detect phishing in URL or email using trained model"""
    try:
        if detector is None:
            return {
                "error": "Phishing detector not available",
                "is_phishing": False,
                "phishing_score": 0.0,
                "recommendation": "Detector module not loaded"
            }
        
        # Use the phishing detector model
        result = detector.predict(request.message)
        
        # Save to database for tracking
        detection_record = {
            "session_id": request.session_id or str(uuid.uuid4()),
            "input": request.message,
            "result": result,
            "timestamp": datetime.utcnow(),
            "investigation_type": "phishing_detection"
        }
        await db.phishing_detections.insert_one(detection_record)
        
        return result
    except Exception as e:
        logger.error(f"Error in phishing detection: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/url-scan")
async def url_scan(request: ChatInvestigateRequest):
    """Scan URL using phishing detector model with feature extraction"""
    try:
        from url_feature_extractor import URLFeatureExtractor
        
        url = request.message.strip()
        
        # Extract features from URL
        extractor = URLFeatureExtractor()
        features = extractor.extract_features(url)
        
        if not features:
            return {
                "error": "Failed to extract features from URL",
                "url": url,
                "is_phishing": False,
                "phishing_score": 0.0
            }
        
        # Run through detector
        if detector is None:
            return {
                "error": "Phishing detector not available",
                "url": url,
                "is_phishing": False,
                "phishing_score": 0.0
            }
        
        result = detector.predict_url(features)
        
        # Format response for UI
        response = {
            "url": url,
            "is_phishing": result.get("is_phishing", False),
            "phishing_score": result.get("phishing_score", 0),
            "threat_type": result.get("threat_type", "unknown"),
            "confidence": result.get("confidence", 0),
            "suspicious_elements": result.get("suspicious_elements", []),
            "recommendation": result.get("recommendation", ""),
            "inference_time_ms": result.get("inference_time_ms", 0),
            "extracted_features": features
        }
        
        # Save to database
        scan_record = {
            "session_id": request.session_id or str(uuid.uuid4()),
            "url": url,
            "result": response,
            "timestamp": datetime.utcnow(),
            "investigation_type": "url_scan"
        }
        await db.url_scans.insert_one(scan_record)
        
        return response
        
    except Exception as e:
        logger.error(f"Error in URL scan: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))