import sys
import os
import json
import logging

sys.path.append(os.getcwd())

from dashboard_app.services.llm_service import llm_service

logging.basicConfig(level=logging.INFO)

def test_evaluation():
    print("Testing AI Evaluation with Gemini 3.1 Flash Lite Preview...")
    context = {
        'portfolio': {
            'total_value': 1500,
            'total_cash': 500,
            'total_pnl': 50,
            'positions': [
                {'symbol': 'NESN', 'description': 'Nestle SA', 'value': 200, 'pnl': 5},
                {'symbol': 'ROG', 'description': 'Roche Holding AG', 'value': 300, 'pnl': 10},
                {'symbol': 'CHSPI', 'description': 'iShares Core SPI CH', 'value': 500, 'pnl': 35}
            ]
        },
        'news': [],
        'goals': {}
    }
    
    try:
        results = llm_service.generate_portfolio_evaluation(context, claude_model='gemini-3.1-flash-lite-preview')
        gemini_result = results.get('gemini', {})
        
        if 'error' in gemini_result:
            print(f"FAILED: {gemini_result['error']}")
        else:
            print("SUCCESS! Evaluation responded.")
            print(f"Summary: {gemini_result.get('executive_summary')}")
            print(f"Detailed Analysis: {gemini_result.get('detailed_analysis')}")
            
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")

if __name__ == "__main__":
    test_evaluation()
