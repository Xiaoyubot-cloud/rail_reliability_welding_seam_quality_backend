#!/usr/bin/env python3
"""
Test the /api/welding-devices endpoint directly
"""
import requests
import sys

BASE_URL = "http://10.0.10.46:8000"

def test_devices_endpoint():
    print("="*70)
    print("TESTING /api/welding-devices ENDPOINT")
    print("="*70)
    print()

    try:
        print(f"URL: {BASE_URL}/api/welding-devices")
        response = requests.get(f"{BASE_URL}/api/welding-devices", timeout=10)

        print(f"Status Code: {response.status_code}")
        print(f"Content-Type: {response.headers.get('content-type')}")
        print()

        if response.status_code == 200:
            try:
                data = response.json()
                print(f"SUCCESS: Found {len(data)} devices")
                print()
                if len(data) > 0:
                    print("First 5 devices:")
                    for i, device in enumerate(data[:5], 1):
                        print(f"  {i}. {device}")
                    if len(data) > 5:
                        print(f"  ... and {len(data) - 5} more")
                return True
            except:
                print(f"ERROR: Response is not JSON: {response.text[:200]}")
                return False
        elif response.status_code == 404:
            print("ERROR: Endpoint not found (404)")
            print()
            print("The server doesn't recognize /api/welding-devices")
            return False
        else:
            print(f"ERROR: Unexpected status: {response.text[:200]}")
            return False

    except requests.exceptions.ConnectionError:
        print("ERROR: Cannot connect to server")
        print("Is the Flask server running on 10.0.10.46:8000?")
        return False
    except Exception as e:
        print(f"ERROR: {e}")
        return False

if __name__ == "__main__":
    success = test_devices_endpoint()
    sys.exit(0 if success else 1)
