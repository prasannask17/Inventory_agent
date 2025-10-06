"""
Core business rules and logic for inventory management decisions
"""
from typing import Dict, List, Any

class InventoryBusinessRules:
    """Rule-based inventory decision engine"""
    
    def generate_recommendations(self, metrics_summary: Dict[str, Any]) -> Dict[str, Any]:
        """Generate recommendations using pure business logic"""
        recommendations = []
        
        for item in metrics_summary.get('products', []):
            recommendation = self._evaluate_single_product(item)
            recommendations.append(recommendation)
        
        return {
            "recommendations": recommendations
        }
    
    def _evaluate_single_product(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate a single product and generate recommendation"""
        days_stock = item['days_of_stock']
        safety_buffer = item['safety_buffer_days']
        lead_time = item['lead_time_days']
        avg_sales = item['avg_daily_sales']
        current_stock = item['current_stock']
        trend_factor = item.get('trend_factor', 1.0)
        seasonality_factor = item.get('seasonality_factor', 1.0)
        
        # Core decision logic
        action, quantity, justification = self._make_inventory_decision(
            days_stock, safety_buffer, lead_time, avg_sales, 
            trend_factor, seasonality_factor
        )
        
        return {
            "city": item['city'],
            "sku": item['product_id'],
            "action": action,
            "qty": quantity,
            "justification": justification,
            "evidence": {
                "avg_daily_sales": round(avg_sales, 1),
                "days_of_stock": round(days_stock, 1),
                "lead_time_days": lead_time,
                "current_stock": current_stock,
                "safety_buffer_days": safety_buffer
            }
        }
    
    def _make_inventory_decision(self, days_stock: float, safety_buffer: int, 
                                lead_time: int, avg_sales: float,
                                trend_factor: float, seasonality_factor: float) -> tuple:
        """Core inventory decision logic"""
        
        # Debug prints
        print(f"DEBUG: days_stock={days_stock}, safety_buffer={safety_buffer}, lead_time={lead_time}")
        print(f"DEBUG: avg_sales={avg_sales}, trend_factor={trend_factor}, seasonality_factor={seasonality_factor}")
        
        # Adjust for trends and seasonality
        #adjusted_demand = avg_sales * max(trend_factor, 0.5) * seasonality_factor
        adjusted_demand = avg_sales
        print(f"DEBUG: adjusted_demand={adjusted_demand}")
        
        if days_stock < lead_time:
            # Critical - urgent reorder needed
            action = "reorder"
            quantity = int(adjusted_demand * (lead_time + safety_buffer)* 1.5)  # Order extra to cover uncertainties
            print(f"DEBUG REORDER: quantity = int({adjusted_demand} * ({lead_time} + {safety_buffer}) * 1.5) = int({adjusted_demand * (lead_time + safety_buffer) * 1.5}) = {quantity}")
            justification = f"Urgent reorder needed: {days_stock:.1f} days remaining vs {lead_time}-day lead time"
            
        elif days_stock < safety_buffer:
            # Below safety buffer - restock needed
            action = "restock"
            # Use avg daily sales to calculate quantity - restock proportionally to actual sales
            quantity = int(avg_sales * safety_buffer * 2 * max(trend_factor, 0.8) * seasonality_factor)
            justification = f"Restock required: {days_stock:.1f} days vs {safety_buffer}-day safety buffer. Restocking {quantity} units based on {avg_sales:.1f} daily sales"
            
        elif days_stock > safety_buffer * 2:
            # Overstocked - hold
            action = "hold"
            quantity = 0
            justification = f"Overstocked: {days_stock:.1f} days vs {safety_buffer * 2}-day threshold"
            
        else:
            # Adequate levels
            action = "no_action"
            quantity = 0
            justification = f"Optimal stock level: {days_stock:.1f} days of coverage"
        
        # Add trend/seasonality context to justification
        if trend_factor > 1.2:
            justification += f" (Growing demand: +{(trend_factor-1)*100:.0f}%)"
        elif trend_factor < 0.8:
            justification += f" (Declining demand: {(1-trend_factor)*100:.0f}%)"
        
        if seasonality_factor > 1.1:
            justification += f" (High season: +{(seasonality_factor-1)*100:.0f}%)"
        elif seasonality_factor < 0.9:
            justification += f" (Low season: -{(1-seasonality_factor)*100:.0f}%)"
        
        return action, quantity, justification