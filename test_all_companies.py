#!/usr/bin/env python3
from main import app

client = app.test_client()

print("Testing query with ALL companies (0-20) and ALL devices")
print("=" * 70)

# Test with all companies and all devices
resp = client.get('/api/query-data/comprehensive?start_date=2025-11-01&end_date=2025-11-01&company_ids=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20&device_ids=A1-001H,A1-27,A1-26,A1-41,A1-47,XIAOYU-yYz7Xomu,A1-8,A1-007S,A1-32,A1-24,XIAOYU-MUelp3A4,A1-37,A1-44,A1-50,A1-18,金山云仿真,A1-25,A1-10,A1-12,A1-21,A1-20,panteng-test,A1-13,A1-16,A1-29')

print(f"Status: {resp.status_code}")
if resp.status_code == 200:
    data = resp.get_json()
    if data.get('success'):
        total = data.get('data', {}).get('summary', {}).get('total_records')
        print(f"SUCCESS: {total} records found")
        print()

        if total == 0:
            print("❌ PROBLEM: Still 0 records even with all filters!")
            print()
            print("Check position_stats:", data.get('data', {}).get('position_stats'))
            print("Check raw_data length:", len(data.get('data', {}).get('raw_data', [])))
        else:
            print("✅ Data found!")
            print(f"Position stats: {len(data.get('data', {}).get('position_stats', {}))} positions")
            print(f"Raw data: {len(data.get('data', {}).get('raw_data', []))} records")
    else:
        print(f"Error: {data.get('error')}")
else:
    print(f'Error: {resp.get_json()}')
