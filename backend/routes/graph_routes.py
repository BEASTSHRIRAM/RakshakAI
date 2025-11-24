from fastapi import APIRouter, HTTPException
import logging
import random
from typing import List

from models import GraphDataResponse, GraphNode, GraphRelationship

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/graph", tags=["graph"])

@router.get("/mock-data", response_model=GraphDataResponse)
async def get_mock_graph_data():
    """Return mock Neo4j graph data for visualization"""
    try:
        # Mock nodes
        nodes = [
            GraphNode(
                id="ip_1",
                label="IP",
                properties={
                    "name": "192.168.1.100",
                    "risk_score": 2.5,
                    "type": "source"
                }
            ),
            GraphNode(
                id="domain_1",
                label="Domain",
                properties={
                    "name": "suspicious-site.com",
                    "risk_score": 8.5,
                    "type": "target"
                }
            ),
            GraphNode(
                id="ip_2",
                label="IP",
                properties={
                    "name": "203.0.113.50",
                    "risk_score": 7.0,
                    "type": "infrastructure"
                }
            ),
            GraphNode(
                id="url_1",
                label="URL",
                properties={
                    "name": "https://phishing-example.com/login",
                    "risk_score": 9.0,
                    "type": "threat"
                }
            ),
            GraphNode(
                id="domain_2",
                label="Domain",
                properties={
                    "name": "cdn-provider.net",
                    "risk_score": 3.0,
                    "type": "infrastructure"
                }
            ),
            GraphNode(
                id="ip_3",
                label="IP",
                properties={
                    "name": "198.51.100.75",
                    "risk_score": 6.5,
                    "type": "intermediate"
                }
            )
        ]
        
        # Mock relationships
        relationships = [
            GraphRelationship(
                source="ip_1",
                target="domain_1",
                type="CONNECTS_TO"
            ),
            GraphRelationship(
                source="domain_1",
                target="ip_2",
                type="RESOLVES_TO"
            ),
            GraphRelationship(
                source="ip_2",
                target="url_1",
                type="HOSTS"
            ),
            GraphRelationship(
                source="domain_1",
                target="domain_2",
                type="REFERENCES"
            ),
            GraphRelationship(
                source="domain_2",
                target="ip_3",
                type="RESOLVES_TO"
            ),
            GraphRelationship(
                source="ip_3",
                target="url_1",
                type="REDIRECTS_TO"
            )
        ]
        
        return GraphDataResponse(
            nodes=nodes,
            relationships=relationships
        )
    
    except Exception as e:
        logger.error(f"Error generating mock graph data: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))