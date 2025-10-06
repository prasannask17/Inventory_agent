"""
Data models and type definitions for inventory management system
"""
from dataclasses import dataclass
from typing import Dict, List, Any, Optional

@dataclass
class InventoryMetrics:
    """Compact metrics for LLM processing"""
    product_id: str
    city: str
    avg_daily_sales: float
    current_stock: int
    days_of_stock: float
    lead_time_days: int
    safety_buffer_days: int
    trend_factor: float
    seasonality_factor: float

@dataclass
class QueryRequest:
    """Structure for inventory query requests"""
    city: str
    skus: List[str]
    factors: List[str]
    description: Optional[str] = None

@dataclass
class Recommendation:
    """Individual inventory recommendation"""
    city: str
    sku: str
    action: str  # restock|hold|reorder|no_action
    qty: int
    justification: str
    evidence: Dict[str, Any]

@dataclass
class RecommendationResult:
    """Complete recommendation result set"""
    query: QueryRequest
    query_number: int
    recommendations: List[Recommendation]
    timestamp: str