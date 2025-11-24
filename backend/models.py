from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid

# Chat Models
class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = None

class ChatInvestigateRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    investigation_type: str = "general"  # general, ip_scan, url_scan, message_analysis

class ChatHistoryResponse(BaseModel):
    session_id: str
    messages: List[ChatMessage]

# Intelligence Models
class IPIntelligenceRequest(BaseModel):
    ip_address: str
    session_id: str

class IPIntelligenceResponse(BaseModel):
    ip: str
    type: str
    location: str
    risk_score: float
    reputation: str
    threats: List[str]
    sources: Dict[str, Any]

class URLIntelligenceRequest(BaseModel):
    url: str
    session_id: str

class URLIntelligenceResponse(BaseModel):
    url: str
    domain: str
    risk_score: float
    reputation: str
    threats: List[str]
    dns_records: Dict[str, Any]

# Graph Models
class GraphNode(BaseModel):
    id: str
    label: str
    properties: Dict[str, Any]

class GraphRelationship(BaseModel):
    source: str
    target: str
    type: str

class GraphDataResponse(BaseModel):
    nodes: List[GraphNode]
    relationships: List[GraphRelationship]

# Report Models
class ReportGenerateRequest(BaseModel):
    session_id: str
    report_type: str = "summary"  # summary or detailed

class ReportGenerateResponse(BaseModel):
    report_id: str
    download_url: str
    created_at: datetime
    status: str

# Session Model
class ChatSession(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    investigation_type: str = "general"
    status: str = "active"  # active or closed