"""
Test Swiss Tax Export Functionality
====================================

This script tests all export API endpoints to verify functionality.
"""

import requests
import json
from datetime import datetime, timedelta

BASE_URL = "http://localhost:5000"

def test_api_endpoint(name, url, expected_content_type=None):
    """Test a single API endpoint"""
    print(f"\n{'=' * 70}")
    print(f"Testing: {name}")
    print(f"URL: {url}")
    print(f"{'=' * 70}")
    
    try:
        response = requests.get(url, timeout=10)
        print(f"✓ Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print(f"✓ Content-Type: {response.headers.get('Content-Type', 'N/A')}")
            print(f"✓ Content-Length: {len(response.content)} bytes")
            
            # Preview content
            if 'json' in response.headers.get('Content-Type', ''):
                data = response.json()
                print(f"\n📊 JSON Response Preview:")
                print(json.dumps(data, indent=2)[:500] + "...")
            elif 'text' in response.headers.get('Content-Type', ''):
                print(f"\n📄 Text Response Preview:")
                print(response.text[:500] + "...")
            elif 'csv' in response.headers.get('Content-Type', ''):
                print(f"\n📊 CSV Response Preview:")
                print(response.text[:500] + "...")
            else:
                print(f"\n📦 Binary response (Excel/Other)")
            
            print(f"\n✅ SUCCESS: {name}")
            return True
        else:
            print(f"\n❌ FAILED: HTTP {response.status_code}")
            print(f"Response: {response.text[:200]}")
            return False
            
    except requests.exceptions.ConnectionError:
        print(f"❌ FAILED: Cannot connect to dashboard at {BASE_URL}")
        print("   Make sure the dashboard is running!")
        return False
    except Exception as e:
        print(f"❌ FAILED: {str(e)}")
        return False

def main():
    """Run all export tests"""
    print("\n" + "=" * 70)
    print("🇨🇭 SWISS TAX EXPORT FUNCTIONALITY TEST SUITE")
    print("=" * 70)
    print(f"Testing dashboard at: {BASE_URL}")
    print(f"Test started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Check if dashboard is running
    try:
        response = requests.get(BASE_URL, timeout=5)
        print(f"✓ Dashboard is running")
    except:
        print(f"\n❌ ERROR: Dashboard is not running at {BASE_URL}")
        print("   Please start the dashboard first:")
        print("   cd f:\\GitRepo\\IBKR\\ibkr_portfolio_manager")
        print("   python production_dashboard.py")
        return
    
    results = {}
    
    # Test 1: DA-1 Export (JSON)
    results['da1_json'] = test_api_endpoint(
        "DA-1 Tax Form (JSON)",
        f"{BASE_URL}/api/export/da1?year=2025&format=json"
    )
    
    # Test 2: DA-1 Export (Text)
    results['da1_txt'] = test_api_endpoint(
        "DA-1 Tax Form (Text Report)",
        f"{BASE_URL}/api/export/da1?year=2025&format=txt"
    )
    
    # Test 3: DA-1 Export (CSV)
    results['da1_csv'] = test_api_endpoint(
        "DA-1 Tax Form (CSV)",
        f"{BASE_URL}/api/export/da1?year=2025&format=csv"
    )
    
    # Test 4: Transaction History (CSV)
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=90)).strftime('%Y-%m-%d')
    results['transactions_csv'] = test_api_endpoint(
        "Transaction History (CSV)",
        f"{BASE_URL}/api/export/transactions?start_date={start_date}&end_date={end_date}&format=csv"
    )
    
    # Test 5: Transaction History (Excel)
    results['transactions_excel'] = test_api_endpoint(
        "Transaction History (Excel)",
        f"{BASE_URL}/api/export/transactions?start_date={start_date}&end_date={end_date}&format=excel"
    )
    
    # Test 6: Transaction History (JSON)
    results['transactions_json'] = test_api_endpoint(
        "Transaction History (JSON)",
        f"{BASE_URL}/api/export/transactions?start_date={start_date}&end_date={end_date}&format=json"
    )
    
    # Test 7: Performance Report (YTD, JSON)
    results['performance_ytd_json'] = test_api_endpoint(
        "Performance Report (YTD, JSON)",
        f"{BASE_URL}/api/export/performance?period=YTD&format=json"
    )
    
    # Test 8: Performance Report (YTD, Text)
    results['performance_ytd_txt'] = test_api_endpoint(
        "Performance Report (YTD, Text)",
        f"{BASE_URL}/api/export/performance?period=YTD&format=txt"
    )
    
    # Test 9: Performance Report (1M)
    results['performance_1m'] = test_api_endpoint(
        "Performance Report (1 Month)",
        f"{BASE_URL}/api/export/performance?period=1M&format=json"
    )
    
    # Test 10: Performance Report (3M)
    results['performance_3m'] = test_api_endpoint(
        "Performance Report (3 Months)",
        f"{BASE_URL}/api/export/performance?period=3M&format=json"
    )
    
    # Test 11: Performance Report (ALL)
    results['performance_all'] = test_api_endpoint(
        "Performance Report (All Time)",
        f"{BASE_URL}/api/export/performance?period=ALL&format=json"
    )
    
    # Test 12: Goals Progress (JSON)
    results['goals_json'] = test_api_endpoint(
        "Financial Goals Progress (JSON)",
        f"{BASE_URL}/api/export/goals?format=json"
    )
    
    # Test 13: Goals Progress (Text)
    results['goals_txt'] = test_api_endpoint(
        "Financial Goals Progress (Text)",
        f"{BASE_URL}/api/export/goals?format=txt"
    )
    
    # Print Summary
    print("\n" + "=" * 70)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 70)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    percentage = (passed / total * 100) if total > 0 else 0
    
    print(f"\nTotal Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Success Rate: {percentage:.1f}%\n")
    
    # List failed tests
    failed_tests = [name for name, result in results.items() if not result]
    if failed_tests:
        print("❌ Failed Tests:")
        for test in failed_tests:
            print(f"   - {test}")
    else:
        print("✅ ALL TESTS PASSED!")
    
    print("\n" + "=" * 70)
    print(f"Test completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    
    # Export locations reminder
    print("\n📁 Exported Files Location:")
    print("   f:\\GitRepo\\IBKR\\ibkr_portfolio_manager\\exports\\")
    
    return passed == total

if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
