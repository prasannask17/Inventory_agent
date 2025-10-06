import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import requests
from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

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

class LLMProvider:
    """Base class for LLM providers"""
    
    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model
    
    def generate_recommendations(self, metrics_summary: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError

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
        # Limit to 2 sample products for data security compliance
        products = metrics_summary.get('products', [])
        sample_products = products[:2]
        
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
        recommendations = []
        
        for item in metrics_summary.get('products', []):
            days_stock = item['days_of_stock']
            safety_buffer = item['safety_buffer_days']
            lead_time = item['lead_time_days']
            avg_sales = item['avg_daily_sales']
            current_stock = item['current_stock']
            
            # Simple rule-based logic
            if days_stock < lead_time:
                action = "reorder"
                quantity = int(avg_sales * (lead_time + safety_buffer) * 1.5)
                justification = f"Stockout risk in {days_stock:.1f} days vs {lead_time}-day lead time"
            elif days_stock < safety_buffer:
                action = "restock"
                quantity = int(avg_sales * safety_buffer * 2)
                justification = f"Below safety buffer: {days_stock:.1f} days vs {safety_buffer}-day buffer"
            elif days_stock > safety_buffer * 2:
                action = "hold"
                quantity = 0
                justification = f"Overstocked: {days_stock:.1f} days vs {safety_buffer * 2}-day threshold"
            else:
                action = "no_action"
                quantity = 0
                justification = f"Adequate stock: {days_stock:.1f} days of coverage"
            
            recommendations.append({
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
            })
        
        return {
            "recommendations": recommendations
        }

class InventoryAgent:
    """Main Inventory & Operations Manager Agent"""
    
    def __init__(self, llm_provider: LLMProvider):
        self.llm_provider = llm_provider
    
    def load_data(self) -> Dict[str, pd.DataFrame]:
        """Load sales, stock, and metadata from standard files"""
        data = {}
        
        try:
            # Load sales data - try different possible filenames and locations
            sales_files = [
                'sales_sample.csv', 'Sales_sample.csv', 'sales.csv',
                'AI and Data Hiring - Sales - bquxjob_64ccd08e_199878ea096.csv',
                'inventory_agent/AI and Data Hiring - Sales - bquxjob_64ccd08e_199878ea096.csv'
            ]
            for filename in sales_files:
                if os.path.exists(filename):
                    print(f"Loading sales data from: {filename}")
                    data['sales'] = pd.read_csv(filename)
                    print(f"Sales data loaded: {data['sales'].shape}")
                    break
            else:
                print("Error: No sales data file found. Expected files: sales_sample.csv")
                return {}
            
            # Load stock data - try different possible filenames and locations
            stock_files = [
                'stock_sample.csv', 'Stock_sample.csv', 'stock.csv',
                'AI and Data Hiring - Stock - stock.csv',
                'inventory_agent/AI and Data Hiring - Stock - stock.csv'
            ]
            for filename in stock_files:
                if os.path.exists(filename):
                    print(f"Loading stock data from: {filename}")
                    data['stock'] = pd.read_csv(filename)
                    print(f"Stock data loaded: {data['stock'].shape}")
                    break
            else:
                print("Error: No stock data file found. Expected files: stock_sample.csv")
                return {}
            
            # Load metadata (optional)
            meta_files = ['meta.json', 'metadata.json', 'inventory_agent/meta.json', 'inventory_agent/metadata.json']
            for filename in meta_files:
                if os.path.exists(filename):
                    print(f"Loading metadata from: {filename}")
                    with open(filename, 'r') as f:
                        meta_data = json.load(f)
                        # Convert to DataFrame for consistency
                        lead_times = meta_data.get('lead_time_days', {})
                        data['meta'] = pd.DataFrame([
                            {'product_id': k, 'lead_time_days': v, 'safety_buffer_days': 3}
                            for k, v in lead_times.items()
                        ])
                        print(f"Meta data loaded: {len(lead_times)} products")
                    break
            else:
                print("No metadata file found - using defaults")
            
            return data
        
        except Exception as e:
            print(f"Error loading data: {e}")
            return {}
    
    def load_query(self, query_file: str = "query.json") -> List[Dict[str, Any]]:
        """Load query from JSON file - returns list of queries"""
        # Try multiple possible locations
        query_files = [
            query_file,
            f"inventory_agent/{query_file}",
            f"example_requests/{query_file}"
        ]
        
        for filepath in query_files:
            try:
                if os.path.exists(filepath):
                    with open(filepath, 'r') as f:
                        query_data = json.load(f)
                        print(f"Query loaded from {filepath}: {query_data}")
                        
                        # Handle array of queries
                        if isinstance(query_data, list):
                            return query_data
                        else:
                            # Single query object - wrap in list
                            return [query_data]
            except Exception as e:
                print(f"Error loading query from {filepath}: {e}")
                continue
        
        print(f"Query file not found in any of these locations: {query_files}")
        return []
    
    def compute_metrics(self, data: Dict[str, pd.DataFrame], query: Dict[str, Any]) -> List[InventoryMetrics]:
        """Compute compact aggregates locally"""
        
        if 'sales' not in data or 'stock' not in data:
            print("Missing required data files")
            return []
        
        sales_df = data['sales'].copy()
        stock_df = data['stock'].copy()
        meta_df = data.get('meta', pd.DataFrame())
        
        print(f"Sales columns: {list(sales_df.columns)}")
        print(f"Stock columns: {list(stock_df.columns)}")
        
        # Identify columns flexibly
        product_col = self._find_column(sales_df, ['product_id', 'sku', 'product', 'item'])
        city_col = self._find_column(sales_df, ['city_name', 'city', 'location', 'region'])
        sales_col = self._find_column(sales_df, ['units_sold', 'sales', 'sold', 'units', 'quantity'])
        date_col = self._find_column(sales_df, ['date', 'time', 'day'])
        
        if not product_col or not sales_col:
            print("Error: Could not identify required columns")
            return []
        
        # Convert date column if found
        if date_col:
            sales_df[date_col] = pd.to_datetime(sales_df[date_col], errors='coerce')
        
        # Debug: Show unique values in your data before filtering
        print(f"\nApplying filters from query: {query}")
        print(f"Unique cities in sales data: {sales_df[city_col].unique() if city_col else 'No city column'}")
        print(f"Unique products in sales data: {sales_df[product_col].unique()[:10] if product_col else 'No product column'}...")
        
        # Apply filters from query
        if query.get('city'):
            target_city = query['city']
            print(f"Looking for city: '{target_city}'")
            if city_col:
                original_count = len(sales_df)
                # Case-insensitive city matching
                sales_df = sales_df[sales_df[city_col].str.lower() == target_city.lower()]
                print(f"Sales data after city filter: {len(sales_df)} rows (was {original_count})")
                
                stock_df = self._filter_stock_by_city_insensitive(stock_df, target_city)
                print(f"Stock data after city filter: {len(stock_df)} rows")
            else:
                print(f"Warning: City filter requested but no city column found")
        
        if query.get('skus'):
            target_skus = query['skus']
            print(f"Looking for SKUs: {target_skus}")
            
            # Handle both SKU-2 and SKU2 formats
            normalized_target_skus = []
            for sku in target_skus:
                normalized_target_skus.append(sku)  # Original format
                normalized_target_skus.append(sku.replace('-', ''))  # Remove hyphens
                normalized_target_skus.append(sku.replace('_', ''))  # Remove underscores
            
            print(f"Normalized SKU search list: {normalized_target_skus}")
            
            original_count = len(sales_df)
            sales_df = sales_df[sales_df[product_col].isin(normalized_target_skus)]
            print(f"Sales data after SKU filter: {len(sales_df)} rows (was {original_count})")
            
            stock_df = self._filter_stock_by_skus_normalized(stock_df, normalized_target_skus)
            print(f"Stock data after SKU filter: {len(stock_df)} rows")
        
        if len(sales_df) == 0:
            print("No data remaining after applying filters")
            return []
        
        print(f"Filtered data - Sales: {sales_df.shape}, Stock: {stock_df.shape}")
        
        # Compute metrics
        metrics = []
        group_cols = [product_col]
        if city_col:
            group_cols.append(city_col)
        
        for group_values, group in sales_df.groupby(group_cols):
            if isinstance(group_values, tuple):
                product_id = group_values[0]
                city = group_values[1] if len(group_values) > 1 else "Default_City"
            else:
                product_id = group_values
                city = "Default_City"
            
            # Compute sales metrics
            avg_daily_sales = group[sales_col].mean()
            
            # Get stock information
            current_stock = self._get_stock_for_product(stock_df, product_id, city)
            
            # Calculate days of stock
            days_of_stock = current_stock / avg_daily_sales if avg_daily_sales > 0 else 0
            
            # Get metadata
            lead_time_days, safety_buffer_days = self._get_metadata(meta_df, product_id)
            
            # Calculate trend and seasonality
            trend_factor = self._calculate_trend(group, date_col, sales_col)
            seasonality_factor = self._calculate_seasonality()
            
            metrics.append(InventoryMetrics(
                product_id=str(product_id),
                city=str(city),
                avg_daily_sales=float(avg_daily_sales),
                current_stock=int(current_stock),
                days_of_stock=float(days_of_stock),
                lead_time_days=int(lead_time_days),
                safety_buffer_days=int(safety_buffer_days),
                trend_factor=float(trend_factor),
                seasonality_factor=float(seasonality_factor)
            ))
        
        print(f"Computed metrics for {len(metrics)} product-city combinations")
        return metrics
    
    def _find_column(self, df: pd.DataFrame, keywords: List[str]) -> Optional[str]:
        """Find column that matches any of the keywords"""
        for col in df.columns:
            if any(keyword in col.lower() for keyword in keywords):
                return col
        return None
    
    def _filter_stock_by_city_insensitive(self, stock_df: pd.DataFrame, city: str) -> pd.DataFrame:
        """Filter stock data by city (case-insensitive)"""
        city_col = self._find_column(stock_df, ['city_name', 'city', 'location', 'region'])
        if city_col:
            return stock_df[stock_df[city_col].str.lower() == city.lower()]
        return stock_df
    
    def _filter_stock_by_skus_normalized(self, stock_df: pd.DataFrame, normalized_skus: List[str]) -> pd.DataFrame:
        """Filter stock data by normalized SKUs (handles different formats)"""
        product_col = self._find_column(stock_df, ['product_id', 'sku', 'product', 'item'])
        if product_col:
            return stock_df[stock_df[product_col].isin(normalized_skus)]
        return stock_df
    
    def _get_stock_for_product(self, stock_df: pd.DataFrame, product_id: str, city: str) -> int:
        """Get current stock for a specific product and city"""
        product_col = self._find_column(stock_df, ['product_id', 'sku', 'product', 'item'])
        city_col = self._find_column(stock_df, ['city_name', 'city', 'location', 'region'])
        stock_col = self._find_column(stock_df, ['stock', 'inventory', 'quantity', 'current'])
        
        if not product_col or not stock_col:
            print(f"❌ Stock columns not found - Product: {product_col}, Stock: {stock_col}")
            return 0
        
        print(f"🔍 Looking for stock: {product_id} in {city}")
        
        # Try to match by both product and city
        if city_col:
            # Fixed: Use proper case-insensitive matching for both conditions
            stock_row = stock_df[
                (stock_df[product_col] == product_id) & 
                (stock_df[city_col].str.lower() == city.lower())
            ]
            print(f"   Exact match (product + city): {len(stock_row)} rows")
            if len(stock_row) > 0:
                stock_value = stock_row[stock_col].iloc[0]
                print(f"   ✅ Found stock: {stock_value}")
                return int(stock_value)  # Ensure integer return
        else:
            stock_row = stock_df[stock_df[product_col] == product_id]
            print(f"   Product-only match: {len(stock_row)} rows")
            if len(stock_row) > 0:
                stock_value = stock_row[stock_col].iloc[0]
                print(f"   ✅ Found stock: {stock_value}")
                return int(stock_value)  # Ensure integer return
        
        print(f"   ❌ No stock record found for {product_id} in {city}")
        return 0
    
    def _get_metadata(self, meta_df: pd.DataFrame, product_id: str) -> tuple:
        """Get lead time and safety buffer for product"""
        if len(meta_df) > 0:
            meta_row = meta_df[meta_df['product_id'] == product_id]
            if len(meta_row) > 0:
                lead_time = meta_row['lead_time_days'].iloc[0]
                safety_buffer = meta_row.get('safety_buffer_days', 3).iloc[0]
                return lead_time, safety_buffer
        
        # Default values for quick-commerce
        return 7, 3
    
    def _calculate_trend(self, sales_group: pd.DataFrame, date_col: str = None, sales_col: str = None) -> float:
        """Calculate trend factor (recent vs historical sales)"""
        if len(sales_group) < 14 or not date_col or not sales_col:
            return 1.0
        
        sales_group = sales_group.sort_values(date_col)
        recent_sales = sales_group.tail(7)[sales_col].mean()
        previous_sales = sales_group.iloc[-14:-7][sales_col].mean()
        
        if previous_sales > 0:
            return recent_sales / previous_sales
        return 1.0
    
    def _calculate_seasonality(self) -> float:
        """Calculate seasonality factor (simplified)"""
        current_month = datetime.now().month
        seasonal_multipliers = {
            12: 1.3, 1: 1.2, 2: 1.0,  # Holiday season
            3: 1.1, 4: 1.1, 5: 1.0,   # Spring
            6: 0.9, 7: 0.9, 8: 0.9,   # Summer
            9: 1.0, 10: 1.1, 11: 1.2  # Fall
        }
        return seasonal_multipliers.get(current_month, 1.0)
    
    def prepare_llm_input(self, metrics: List[InventoryMetrics]) -> Dict[str, Any]:
        """Prepare compact JSON for LLM (limited data for security)"""
        products = []
        
        for metric in metrics:
            products.append({
                'product_id': metric.product_id,
                'city': metric.city,
                'avg_daily_sales': round(metric.avg_daily_sales, 2),
                'current_stock': metric.current_stock,
                'days_of_stock': round(metric.days_of_stock, 2),
                'lead_time_days': metric.lead_time_days,
                'safety_buffer_days': metric.safety_buffer_days,
                'trend_factor': round(metric.trend_factor, 3),
                'seasonality_factor': round(metric.seasonality_factor, 3)
            })
        
        return {
            'timestamp': datetime.now().isoformat(),
            'total_products': len(products),
            'products': products
        }
    
    def run(self):
        """Main execution pipeline - processes all queries"""
        print("🚀 Starting Inventory & Operations Analysis...")
        
        # Step 1: Load queries (can be multiple)
        queries = self.load_query()
        if not queries:
            print("Error: Could not load queries")
            return
        
        # Step 2: Load data once
        print("\nLoading sales, stock, and metadata...")
        data = self.load_data()
        if not data:
            print("Error: Could not load data files")
            return
        
        all_results = []
        
        # Step 3: Process each query
        for i, query in enumerate(queries):
            print(f"\n{'='*60}")
            print(f"PROCESSING QUERY {i+1} of {len(queries)}")
            print(f"Query: {query}")
            print('='*60)
            
            # Compute metrics for this query
            print("\nComputing inventory metrics...")
            metrics = self.compute_metrics(data, query)
            if not metrics:
                print(f"Error: No metrics computed for query {i+1}")
                continue
            
            # Prepare LLM input
            print("\nPreparing data for LLM analysis...")
            llm_input = self.prepare_llm_input(metrics)
            
            # Get LLM recommendations
            print("Generating recommendations via LLM...")
            results = self.llm_provider.generate_recommendations(llm_input)
            
            # Add query info to results
            results['query'] = query
            results['query_number'] = i + 1
            
            all_results.append(results)
            
            # Display summary for this query
            print(f"\nQUERY {i+1} RESULTS:")
            self._print_query_summary(results)
        
        # Step 4: Save combined results
        print(f"\n{'='*60}")
        print("SAVING COMBINED RESULTS")
        print('='*60)
        
        combined_results = {
            'timestamp': datetime.now().isoformat(),
            'total_queries_processed': len(all_results),
            'queries': all_results
        }
        
        self.save_combined_results(combined_results)
        
        return combined_results
    
    def _print_query_summary(self, results: Dict[str, Any]):
        """Print summary for a single query"""
        query = results.get('query', {})
        print(f"Target: {query.get('skus', [])} in {query.get('city', 'Unknown')}")
        
        if 'recommendations' in results:
            for rec in results['recommendations']:
                print(f"\n{rec['city']} - {rec['sku']}:")
                print(f"  Action: {rec['action'].upper()}")
                print(f"  Quantity: {rec['qty']}")
                print(f"  Justification: {rec['justification']}")
                
                if 'evidence' in rec:
                    evidence = rec['evidence']
                    print(f"  Current Stock: {evidence.get('current_stock', 'N/A')}")
                    print(f"  Avg Daily Sales: {evidence.get('avg_daily_sales', 'N/A')}")
                    print(f"  Days of Stock: {evidence.get('days_of_stock', 'N/A')}")
    
    def save_combined_results(self, combined_results: Dict[str, Any]):
        """Save combined results from all queries"""
        # Save plan.json
        with open('plan.json', 'w') as f:
            json.dump(combined_results, f, indent=2, default=str)
        
        # Print human-readable summary for all queries
        print("\nCOMBINED INVENTORY RECOMMENDATIONS SUMMARY:")
        print("=" * 50)
        
        for i, query_result in enumerate(combined_results['queries']):
            query = query_result.get('query', {})
            print(f"\nQUERY {i+1}: {query.get('city')} - {query.get('skus')}")
            print("-" * 30)
            
            if 'recommendations' in query_result:
                for rec in query_result['recommendations']:
                    print(f"\n{rec['city']} - {rec['sku']}:")
                    print(f"  Action: {rec['action'].upper()}")
                    print(f"  Quantity: {rec['qty']}")
                    print(f"  Justification: {rec['justification']}")
                    
                    if 'evidence' in rec:
                        evidence = rec['evidence']
                        print(f"  Current Stock: {evidence.get('current_stock', 'N/A')}")
                        print(f"  Avg Daily Sales: {evidence.get('avg_daily_sales', 'N/A')}")
                        print(f"  Days of Stock: {evidence.get('days_of_stock', 'N/A')}")
        
        print(f"\nDetailed recommendations saved to plan.json")
        print(f"Total queries processed: {len(combined_results['queries'])}")

def create_llm_provider(provider_name: str = None, api_key: str = None, model: str = None) -> LLMProvider:
    """Factory function to create LLM providers"""
    
    # Get from environment if not provided
    provider_name = provider_name or os.getenv("LLM_PROVIDER", "openai").lower()
    api_key = api_key or os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY")
    
    if not api_key:
        print("Warning: No API key found. Using fallback recommendations.")
        api_key = "dummy_key"
    
    if provider_name == 'openai':
        return OpenAIProvider(api_key, model or "gpt-4o-mini")
    else:
        raise ValueError(f"Unsupported LLM provider: {provider_name}")

def main():
    """Main entry point"""
    print("🚀 INVENTORY AGENT - MAIN EXECUTION")
    print("=" * 50)
    
    # Initialize LLM provider
    llm_provider = create_llm_provider()
    
    # Initialize and run agent
    agent = InventoryAgent(llm_provider)
    results = agent.run()
    
    if results:
        print("\n✅ Analysis complete!")
    else:
        print("\n❌ Analysis failed!")

if __name__ == "__main__":
    main()