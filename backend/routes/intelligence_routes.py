from fastapi import APIRouter, HTTPException
import logging
import random
from typing import Dict, Any

from models import (
    IPIntelligenceRequest,
    IPIntelligenceResponse,
    URLIntelligenceRequest,
    URLIntelligenceResponse
)
from cerebras_client import CerebrasAIClient

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/intelligence", tags=["intelligence"])

# Initialize Cerebras client
cerebras_client = CerebrasAIClient()

def is_private_ip(ip: str) -> bool:
    """Check if IP is private"""
    parts = ip.split('.')
    if len(parts) != 4:
        return False
    
    first = int(parts[0])
    second = int(parts[1])
    
    # Private IP ranges
    if first == 10:
        return True
    if first == 172 and 16 <= second <= 31:
        return True
    if first == 192 and second == 168:
        return True
    
    return False

@router.post("/ip", response_model=IPIntelligenceResponse)
async def analyze_ip(request: IPIntelligenceRequest):
    """Analyze IP address with AI-powered intelligence"""
    try:
        ip = request.ip_address
        
        # Determine IP type
        ip_type = "private" if is_private_ip(ip) else "public"
        
        # Mock location data
        locations = ["Mumbai, India", "Delhi, India", "Bangalore, India", "Internal Network", "Unknown"]
        location = "Internal Network" if ip_type == "private" else random.choice(locations)
        
        # Get AI analysis
        ai_analysis = await cerebras_client.analyze_ip(ip)
        
        # Mock risk score based on IP type
        if ip_type == "private":
            risk_score = random.uniform(1.0, 3.0)
            reputation = "clean"
            threats = []
        else:
            risk_score = random.uniform(2.0, 8.0)
            reputation = "clean" if risk_score < 4 else ("suspicious" if risk_score < 7 else "malicious")
            threats = [] if risk_score < 4 else ["Potential port scan activity", "Multiple failed login attempts"]
        
        # Mock sources data
        sources = {
            "virustotal": {
                "detections": int(risk_score) if risk_score > 5 else 0,
                "scans": 70
            },
            "abuseipdb": {
                "abuse_confidence_score": int(risk_score * 10),
                "reports": int(risk_score * 2)
            },
            "ai_analysis": ai_analysis["analysis"]
        }
        
        return IPIntelligenceResponse(
            ip=ip,
            type=ip_type,
            location=location,
            risk_score=round(risk_score, 2),
            reputation=reputation,
            threats=threats,
            sources=sources
        )
    
    except Exception as e:
        logger.error(f"Error analyzing IP: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/url", response_model=URLIntelligenceResponse)
async def analyze_url(request: URLIntelligenceRequest):
    """Analyze URL with AI-powered intelligence"""
    try:
        url = request.url
        
        # Extract domain
        domain = url.split('/')[2] if '/' in url else url
        
        # Get AI analysis
        ai_analysis = await cerebras_client.analyze_url(url)
        
        # Mock risk assessment
        suspicious_keywords = ['phishing', 'malware', 'suspicious', 'hack', 'credential']
        is_suspicious = any(keyword in url.lower() for keyword in suspicious_keywords)
        
        risk_score = random.uniform(6.0, 9.0) if is_suspicious else random.uniform(1.0, 4.0)
        reputation = "malicious" if risk_score > 7 else ("suspicious" if risk_score > 4 else "clean")
        
        threats = []
        if is_suspicious:
            threats = ["Potential phishing site", "Domain recently registered", "SSL certificate issues"]
        
        # Mock DNS records
        dns_records = {
            "A": ["192.0.2.1"],
            "MX": ["mail." + domain],
            "NS": ["ns1." + domain, "ns2." + domain],
            "ai_analysis": ai_analysis["analysis"]
        }
        
        return URLIntelligenceResponse(
            url=url,
            domain=domain,
            risk_score=round(risk_score, 2),
            reputation=reputation,
            threats=threats,
            dns_records=dns_records
        )
    
    except Exception as e:
        logger.error(f"Error analyzing URL: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))