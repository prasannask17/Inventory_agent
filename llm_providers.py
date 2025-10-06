"""
LLM providers and integration for inventory recommendations
"""
import json
import requests
from typing import Dict, List, Any
from abc import ABC, abstractmethod
from business_rules import InventoryBusinessRules


class LLMProvider(ABC):
    """Base class for LLM providers"""
    
    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model
    
    @abstractmethod
    def generate_recommendations(self, metrics_summary: Dict[str, Any]) -> Dict[str, Any]:
        """Generate inventory recommendations from metrics"""
        pass

class OpenAIProvider(LLMProvider):
    """OpenAI GPT provider"""
    
    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        super().__init__(api_key, model)
        self.base_url = "https://api.openai.com/v1/chat/completions"
    
    def generate_recommendations(self, metrics_summary: Dict[str, Any]) -> Dict[str, Any]:
        prompt = self._build_prompt(metrics_summary)
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are an expert inventory manager for quick-commerce platforms. Analyze the provided metrics and generate actionable recommendations in the specified JSON format."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.1,
            "max_tokens": 1500
        }
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()
            content = result['choices'][0]['message']['content']
            
            # Extract JSON from response
            if '```json' in content:
                json_start = content.find('```json') + 7
                json_end = content.find('```', json_start)
                content = content[json_start:json_end].strip()
            
            return json.loads(content)
        
        except Exception as e:
            print(f"Error calling OpenAI API: {e}")
            return self._fallback_recommendations(metrics_summary)
    
    def _build_prompt(self, metrics_summary: Dict[str, Any]) -> str:
        """Build prompt for OpenAI API"""
        products = metrics_summary.get('products', [])
        sample_products = products[:2]  # Limit for security
        
        return f"""
Analyze the following inventory metrics and provide recommendations.

SAMPLE DATA (first 2 products):
{json.dumps({'products': sample_products}, indent=2)}

TOTAL PRODUCTS TO ANALYZE: {len(products)}

DECISION RULES:
- If days_of_stock < lead_time_days: recommend "reorder" (urgent manufacturing order)  
- If days_of_stock < safety_buffer_days: recommend "restock"
- If days_of_stock > safety_buffer_days * 2: recommend "hold" (overstocked)
- Otherwise: recommend "no_action"

Consider trend_factor (>1.2 = growing demand, <0.8 = declining) and seasonality_factor.

Provide response in this EXACT JSON format:
{{
    "recommendations": [
        {{
            "city": "string",
            "sku": "string", 
            "action": "restock|hold|reorder|no_action",
            "qty": 0,
            "justification": "Clear business reasoning with specific metrics",
            "evidence": {{
                "avg_daily_sales": 0.0,
                "days_of_stock": 0.0,
                "lead_time_days": 0,
                "current_stock": 0,
                "safety_buffer_days": 0
            }}
        }}
    ]
}}
"""

    def _fallback_recommendations(self, metrics_summary: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback logic when LLM fails"""
        from business_rules import InventoryBusinessRules
        
        rules_engine = InventoryBusinessRules()
        return rules_engine.generate_recommendations(metrics_summary)

class HuggingFaceProvider(LLMProvider):
    """Hugging Face provider for open-source models"""
    
    def __init__(self, api_key: str, model: str = "mistralai/Mixtral-8x7B-Instruct-v0.1"):
        super().__init__(api_key, model)
        self.b