import os
from cerebras.cloud.sdk import Cerebras
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

class CerebrasAIClient:
    def __init__(self):
        self.api_key = os.environ.get('CEREBRAS_API_KEY')
        if not self.api_key:
            raise ValueError("CEREBRAS_API_KEY not found in environment variables")
        
        self.client = Cerebras(api_key=self.api_key)
        self.model = "llama3.1-8b"  # Cerebras Llama model
    
    def get_system_prompt(self, investigation_type: str) -> str:
        """Generate system prompt based on investigation type"""
        base_prompt = """You are RakshakAI, an expert cybersecurity investigator and threat intelligence analyst. 
You help law enforcement and cybersecurity teams analyze threats, investigate incidents, and provide actionable intelligence.

Your responses should be:
- Clear and concise
- Evidence-based
- Structured with proper formatting
- Include risk assessments when relevant
- Provide actionable recommendations
"""
        
        type_prompts = {
            "ip_scan": "\nFocus on IP address analysis, geolocation, reputation, and threat indicators.",
            "url_scan": "\nFocus on URL analysis, domain reputation, DNS records, and web security threats.",
            "message_analysis": "\nFocus on message content analysis, phishing detection, and social engineering indicators.",
            "general": "\nProvide comprehensive cybersecurity investigation assistance."
        }
        
        return base_prompt + type_prompts.get(investigation_type, type_prompts["general"])
    
    async def generate_response(self, messages: List[Dict[str, str]], investigation_type: str = "general") -> str:
        """Generate AI response using Cerebras"""
        try:
            # Prepare messages with system prompt
            full_messages = [
                {"role": "system", "content": self.get_system_prompt(investigation_type)}
            ] + messages
            
            # Call Cerebras API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=full_messages,
                temperature=0.7,
                max_tokens=1024
            )
            
            return response.choices[0].message.content
        
        except Exception as e:
            logger.error(f"Error generating Cerebras response: {str(e)}")
            return f"I apologize, but I encountered an error processing your request. Please try again. Error: {str(e)}"
    
    async def analyze_ip(self, ip_address: str) -> Dict:
        """Analyze IP address using AI"""
        prompt = f"""Analyze this IP address: {ip_address}

Provide:
1. IP type (public/private/reserved)
2. Estimated geolocation
3. Risk assessment (Low/Medium/High)
4. Potential threats or concerns
5. Recommendations

Format as a structured intelligence report."""
        
        messages = [{"role": "user", "content": prompt}]
        response = await self.generate_response(messages, "ip_scan")
        return {"analysis": response}
    
    async def analyze_url(self, url: str) -> Dict:
        """Analyze URL using AI"""
        prompt = f"""Analyze this URL: {url}

Provide:
1. Domain analysis
2. Potential security risks
3. Threat indicators
4. Risk score (0-10)
5. Recommendations

Format as a structured intelligence report."""
        
        messages = [{"role": "user", "content": prompt}]
        response = await self.generate_response(messages, "url_scan")
        return {"analysis": response}