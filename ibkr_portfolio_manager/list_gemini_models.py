
import sys
import os
from google import genai

# Add project root to path
sys.path.append(os.getcwd())

from dotenv import load_dotenv
from config import LLM_CONFIG, DASHBOARD_CONFIG

load_dotenv()

def list_models():
    api_key = os.environ.get(LLM_CONFIG.get('google_api_key_env', 'GOOGLE_API_KEY'))
    if not api_key:
        print("No Google API key found in environment.")
        return
    client = genai.Client(api_key=api_key)
    
    print("Listing available models...")
    try:
        models = client.models.list()
        for m in models:
            print(f"- {m.name} (Supported actions: {m.supported_actions})")
    except Exception as e:
        print(f"Error listing models: {e}")

if __name__ == "__main__":
    list_models()
