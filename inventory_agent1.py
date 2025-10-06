"""
Main Inventory Agent - orchestrates the complete analysis pipeline
"""
import json
from datetime import datetime
from typing import Dict, List, Any

from models import InventoryMetrics, QueryRequest, RecommendationResult
from data_loader import DataLoader, QueryLoader
from metrics_calculator import MetricsCalculator
from llm_providers import LLMProvider
from output_manager import OutputManager

class InventoryAgent:
    """Main Inventory & Operations Manager Agent"""
    
    def __init__(self, llm_provider: LLMProvider):
        self.llm_provider = llm_provider
        self.data_loader = DataLoader()
        self.metrics_calculator = MetricsCalculator()
        self.output_manager = OutputManager()
    
    def run(self, query_file: str = "query.json") -> Dict[str, Any]:
        """Main execution pipeline - processes all queries"""
        print("Starting Inventory & Operations Analysis...")
        
        # Step 1: Load queries
        queries = QueryLoader.load_queries(query_file)
        if not queries:
            print("Error: Could not load queries")
            return {}
        
        # Step 2: Load data once
        print("\nLoading sales, stock, and metadata...")
        data = self.data_loader.load_all_data()
        if not data:
            print("Error: Could not load data files")
            return {}
        
        all_results = []
        
        # Step 3: Process each query
        for i, query in enumerate(queries):
            print(f"\n{'='*60}")
            print(f"PROCESSING QUERY {i+1} of {len(queries)}")
            print(f"Query: {query}")
            print('='*60)
            
            # Compute metrics for this query
            print("\nComputing inventory metrics...")
            metrics = self.metrics_calculator.compute_metrics(data, query)
            if not metrics:
                print(f"Error: No metrics computed for query {i+1}")
                continue
            
            # Generate recommendations
            print("Generating recommendations...")
            result = self._process_single_query(query, metrics, i+1)
            all_results.append(result)
            
            # Display summary
            print(f"\nQUERY {i+1} RESULTS:")
            self.output_manager.print_query_summary(result)
        
        # Step 4: Save combined results
        print(f"\n{'='*60}")
        print("SAVING COMBINED RESULTS")
        print('='*60)
        
        combined_results = {
            'timestamp': datetime.now().isoformat(),
            'total_queries_processed': len(all_results),
            'queries': [self._serialize_result(result) for result in all_results]
        }
        
        self.output_manager.save_results(combined_results)
        
        return combined_results
    
    def _process_single_query(self, query: QueryRequest, metrics: List[InventoryMetrics], 
                             query_number: int) -> RecommendationResult:
        """Process a single query and generate recommendations"""
        
        # Prepare LLM input
        llm_input = self._prepare_llm_input(metrics)
        
        # Get recommendations from LLM
        llm_results = self.llm_provider.generate_recommendations(llm_input)
        
        # Convert to structured result
        return RecommendationResult(
            query=query,
            query_number=query_number,
            recommendations=self._parse_llm_recommendations(llm_results),
            timestamp=datetime.now().isoformat()
        )
    
    def _prepare_llm_input(self, metrics: List[InventoryMetrics]) -> Dict[str, Any]:
        """Prepare compact JSON for LLM analysis"""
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
    
    def _parse_llm_recommendations(self, llm_results: Dict[str, Any]) -> List[Any]:
        """Parse LLM results into recommendation objects"""
        # For now, return raw recommendations
        # Could be enhanced to create proper Recommendation objects
        return llm_results.get('recommendations', [])
    
    def _serialize_result(self, result: RecommendationResult) -> Dict[str, Any]:
        """Serialize RecommendationResult for JSON output"""
        return {
            'query': {
                'city': result.query.city,
                'skus': result.query.skus,
                'factors': result.query.factors,
                'description': result.query.description
            },
            'query_number': result.query_number,
            'recommendations': result.recommendations,
            'timestamp': result.timestamp
        }