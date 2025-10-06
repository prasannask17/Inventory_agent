import os
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_openai_api():
    """Test if OpenAI API key and connection are working"""
    
    # Get API key
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
    
    if not api_key:
        print("❌ No OpenAI API key found in environment variables")
        print("Expected variables: OPENAI_API_KEY or LLM_API_KEY")
        return False
    
    print(f"✅ API key found: {api_key[:8]}...")
    
    # Test API call
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "gpt-4o-mini",
        "messages": [
            {
                "role": "user",
                "content": "Hello, this is a test. Reply with 'API working' if you receive this."
            }
        ],
        "max_tokens": 10
    }
    
    try:
        print("🔄 Testing OpenAI API connection...")
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=10
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            message = result['choices'][0]['message']['content']
            print(f"✅ OpenAI API working! Response: {message}")
            return True
        elif response.status_code == 429:
            print("❌ Rate limit exceeded (429 - Too Many Requests)")
            print("   This means your API key is valid but you've hit rate limits")
            print("   Either wait a while or check your OpenAI usage limits")
            return False
        elif response.status_code == 401:
            print("❌ Authentication failed (401 - Unauthorized)")
            print("   Check if your API key is correct and active")
            return False
        else:
            print(f"❌ API call failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Network error: {e}")
        return False

if __name__ == "__main__":
    print("🧪 OPENAI API TEST")
    print("=" * 30)
    test_openai_api()