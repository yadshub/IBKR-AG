import os
import sys
from anthropic import Anthropic

from dotenv import load_dotenv

sys.path.append(os.getcwd())
from config import LLM_CONFIG, DASHBOARD_CONFIG

load_dotenv()

def list_claude_models():
    api_key = os.environ.get(LLM_CONFIG.get('anthropic_api_key_env', 'ANTHROPIC_API_KEY'))
    if not api_key:
        api_key = DASHBOARD_CONFIG.get('swiss', {}).get('anthropic_api_key')
        
    if not api_key:
        print("No Anthropic API key found.")
        return
        
    client = Anthropic(api_key=api_key)
    try:
        models = client.models.list()
        print("Listing available Claude models:")
        for m in models.data:
            print(f"- {m.id}")
    except Exception as e:
        print(f"Error listing models: {e}")

if __name__ == "__main__":
    list_claude_models()
