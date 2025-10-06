"""
Main application entry point for the Inventory Management Agent
"""
from inventory_agent import InventoryAgent
from provider_factory import ProviderFactory

def main():
    """Main entry point"""
    print("INVENTORY AGENT - MODULAR VERSION")
    print("=" * 50)
    
    try:
        # Initialize LLM provider
        llm_provider = ProviderFactory.create_provider()
        
        # Initialize and run agent
        agent = InventoryAgent(llm_provider)
        results = agent.run()
        
        if results:
            print("\nAnalysis complete!")
        else:
            print("\nAnalysis failed!")
            
    except Exception as e:
        print(f"\nError: {e}")
        print("Check your configuration and data files.")

if __name__ == "__main__":
    main()