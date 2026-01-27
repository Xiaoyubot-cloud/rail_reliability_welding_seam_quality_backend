#!/usr/bin/env python3
"""
Debug exactly what the frontend does when querying Nov 1 with all companies/devices
"""
import requests
import sys

BASE_URL = "http://10.0.10.46:8000"  # Use your actual server address

def debug_frontend_query():
    print("=" * 80)
    print("DEBUGGING FRONTEND QUERY - Nov 1, All Companies, All Devices")
    print("=" * 80)
    print()

    # Step 1: Get devices (what frontend does first)
    print("1. Fetching devices from /api/welding-devices...")
    try:
        response = requests.get(f"{BASE_URL}/api/welding-devices")
        print(f"   Status: {response.status_code}")

        if response.status_code == 200:
            devices = response.json()
            print(f"   Found {len(devices)} devices")
            device_ids = [d['device_id'] for d in devices]
            print(f"   Device IDs: {device_ids[:5]}...")  # Show first 5
            print()
        else:
            print(f"   ERROR: {response.text}")
            print("   Device dropdown will be empty!")
            print()
            return False
    except Exception as e:
        print(f"   EXCEPTION: {e}")
        print("   Cannot connect to device endpoint!")
        print()
        return False

    # Step 2: Query data (what frontend does when you click REFRESH)
    print("2. Querying data for Nov 1...")
    params = {
        'start_date': '2025-11-01',
        'end_date': '2025-11-01',
        'company_ids': '',  # Empty = all companies
        'device_ids': ''    # Empty = all devices
    }
    print(f"   Parameters: {params}")
    print(f"   URL: {BASE_URL}/api/query-data/comprehensive")
    print()

    try:
        response = requests.get(f"{BASE_URL}/api/query-data/comprehensive", params=params)
        print(f"   Status Code: {response.status_code}")
        print(f"   Content-Type: {response.headers.get('content-type')}")
        print()

        if response.status_code == 200:
            data = response.json()
            print(f"   Response 'success': {data.get('success')}")
            print()

            if data.get('success'):
                summary = data.get('data', {}).get('summary', {})
                total_records = summary.get('total_records', 0)

                print(f"   Total Records: {total_records}")
                print(f"   Summary: {summary}")
                print()

                if total_records > 0:
                    print("   ✅ SUCCESS: Data found!")
                    print()
                    print("   Checking what data was returned...")

                    # Check position_stats
                    position_stats = data.get('data', {}).get('position_stats', {})
                    print(f"   Position stats keys: {list(position_stats.keys())}")

                    # Check combined_stats
                    combined_stats = data.get('data', {}).get('combined_stats', {})
                    print(f"   Combined stats keys: {list(combined_stats.keys())[:5]}...")

                    # Check raw_data
                    raw_data = data.get('data', {}).get('raw_data', [])
                    print(f"   Raw data records: {len(raw_data)}")

                    if raw_data:
                        print()
                        print("   First raw data record:")
                        print(f"   {raw_data[0]}")

                    return True
                else:
                    print("   ❌ NO RECORDS FOUND")
                    print()
                    print("   Possible reasons:")
                    print("   - Company filter is too restrictive")
                    print("   - Device filter is too restrictive")
                    print("   - Date filter is wrong")
                    print("   - welding_position filter removed all data")
                    return False
            else:
                error = data.get('error', 'Unknown error')
                print(f"   ❌ API Error: {error}")
                return False
        elif response.status_code == 404:
            print("   ❌ ENDPOINT NOT FOUND (404)")
            print()
            print("   The API endpoint doesn't exist on the server!")
            print("   This means the server doesn't have the latest code.")
            return False
        else:
            print(f"   ❌ HTTP Error: {response.text}")
            return False

    except Exception as e:
        print(f"   EXCEPTION: {e}")
        return False

def main():
    success = debug_frontend_query()

    print()
    print("=" * 80)
    if success:
        print("DIAGNOSIS: Frontend should show data correctly!")
        print()
        print("If frontend is NOT showing data:")
        print("1. Check browser console for JavaScript errors")
        print("2. Verify API response format matches frontend expectations")
        print("3. Check React component state updates")
    else:
        print("DIAGNOSIS: API or data issue detected")
        print()
        print("The problem is NOT with the database - data exists.")
        print("The problem is with the API endpoint or network.")
    print("=" * 80)

if __name__ == "__main__":
    main()
