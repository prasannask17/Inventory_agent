"""
Factory for creating LLM providers with environment configuration
"""
import os
from dotenv import load_dotenv
#from .llm_providers import LLMProvider, OpenAIProvider, HuggingFaceProvider
from llm_providers import LLMProvider, OpenAIProvider, HuggingFaceProvider

# Load environment variables
load_dotenv()

class ProviderFactory:
    """Factory for creating LLM providers"""
    
    @staticmethod
    def create_provider(provider_name: str = None, api_key: str = None, model: str = None) -> LLMProvider:
        """Factory function to create LLM providers"""
        
        # Get from environment if not provided
        provider_name = provider_name or os.getenv("LLM_PROVIDER", "openai").lower()
        api_key = api_key or os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY")
        
        if not api_key:
            print("Warning: No API key found. Using fallback recommendations.")
            api_key = "dummy_key"
        
        if provider_name == 'openai':
            return OpenAIProvider(api_key, model or "gpt-4o-mini")
        elif provider_name == 'huggingface':
            return HuggingFaceProvider(api_key, model or "mistralai/Mixtral-8x7B-Instruct-v0.1")
        else:
            raise ValueError(f"Unsupported LLM provider: {provider_name}")
    
    @staticmethod
    def create_openai_provider(api_key: str = None, model: str = "gpt-4o-mini") -> OpenAIProvider:
        """Create OpenAI provider specifically"""
        api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OpenAI API key required")
        return OpenAIProvider(api_key, model)
    
    @staticmethod
    def create_huggingface_provider(api_key: str = None, model: str = None) -> HuggingFaceProvider:
        """Create HuggingFace provider specifically"""
        api_key = api_key or os.getenv("HUGGINGFACE_API_KEY")
        if not api_key:
            raise ValueError("HuggingFace API key required")
        model = model or "mistralai/Mixtral-8x7B-Instruct-v0.1"
        return HuggingFaceProvider(api_key, model)