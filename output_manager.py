"""
Output management and result formatting utilities
"""
import json
from typing import Dict, Any
from models import RecommendationResult

class OutputManager:
    """Handles output formatting and file saving"""
    
    def print_query_summary(self, result: RecommendationResult):
        """Print summary for a single query result"""
        query = result.query
        print(f"Target: {query.skus} in {query.city}")
        
        for rec in result.recommendations:
            print(f"\n{rec['city']} - {rec['sku']}:")
            print(f"  Action: {rec['action'].upper()}")
            print(f"  Quantity: {rec['qty']}")
            print(f"  Justification: {rec['justification']}")
            
            if 'evidence' in rec:
                evidence = rec['evidence']
                print(f"  Current Stock: {evidence.get('current_stock', 'N/A')}")
                print(f"  Avg Daily Sales: {evidence.get('avg_daily_sales', 'N/A')}")
                print(f"  Days of Stock: {evidence.get('days_of_stock', 'N/A')}")
    
    def save_results(self, combined_results: Dict[str, Any]):
        """Save combined results to file and print summary"""
        # Save detailed JSON
        with open('plan.json', 'w') as f:
            json.dump(combined_results, f, indent=2, default=str)
        
        # Print human-readable summary
        self._print_combined_summary(combined_results)
        
        print(f"\nDetailed recommendations saved to plan.json")
        print(f"Total queries processed: {len(combined_results['queries'])}")
    
    def _print_combined_summary(self, combined_results: Dict[str, Any]):
        """Print human-readable summary for all queries"""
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