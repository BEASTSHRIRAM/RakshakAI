from fastapi import APIRouter, HTTPException
import logging
import uuid
from datetime import datetime

from models import ReportGenerateRequest, ReportGenerateResponse
from database import db

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/reports", tags=["reports"])

@router.post("/generate", response_model=ReportGenerateResponse)
async def generate_report(request: ReportGenerateRequest):
    """Generate investigation report (mock PDF generation)"""
    try:
        # Verify session exists
        session = await db.chat_sessions.find_one({"session_id": request.session_id})
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Generate report ID
        report_id = str(uuid.uuid4())
        
        # Mock report data
        report_data = {
            "report_id": report_id,
            "session_id": request.session_id,
            "report_type": request.report_type,
            "file_path": f"/reports/{report_id}.pdf",
            "created_at": datetime.utcnow(),
            "status": "generated"
        }
        
        # Save to database
        await db.reports.insert_one(report_data)
        
        return ReportGenerateResponse(
            report_id=report_id,
            download_url=f"/api/reports/download/{report_id}",
            created_at=report_data["created_at"],
            status="generated"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating report: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/download/{report_id}")
async def download_report(report_id: str):
    """Download report (mock implementation)"""
    try:
        report = await db.reports.find_one({"report_id": report_id})
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        
        return {
            "message": "Report download endpoint (PDF generation to be implemented)",
            "report_id": report_id,
            "status": "ready"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading report: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))