import time
import requests
import json
from datetime import datetime
from database import SessionLocal
from typing import List, Optional, Dict

HOST = "https://gateway.xiaoyubot.com"
QUERY_MANUAL = "/api.json?action=xiaoyu-api.operation.manual.queryManual"

# Note: In production, use environment variables for tokens
HEADERS = {
    "source": "internal-script",
    "Authorization": "Bearer eyJhbGciOiJIUzUxMiJ9.eyJzdWIiOiJ7XCJjb21wYW55SWRcIjoxLFwiYXBwVHlwZVwiOlwiSU5URVJOQUxfQVBQXCIsXCJ1c2VyVHlwZVwiOlwiZmVpc2h1XCIsXCJ1c2VyUm9sZVwiOlwidXNlclwiLFwidXNlcklkXCI6MjAsXCJ1c2VybmFtZVwiOlwi5ZGo6ZO25bedXCJ9IiwiaWF0IjoxNzY4ODc1NTA5LCJleHAiOjE3Njk0ODAzMDl9.mskE7LaA5GZ-7DQKoLx-rtcQJG4q6-DL-WUhPwHKCh9Zpn3q58JYNnUa7Qm1CBTNPXH8g_3vx32w6Nfh06nQqA",
    "Content-Type": "application/json"
}


class QualityDataService:
    """Service to fetch welding quality data from external API and store in database"""

    def __init__(self):
        self.db = SessionLocal()

    def fetch_quality_data(
        self,
        company_id: int,
        start_date: datetime,
        end_date: datetime,
        device_ids: Optional[List[str]] = None
    ) -> Dict:
        """Fetch quality data from external API for specified company and date range"""

        # Convert datetime to milliseconds
        start_time_ms = int(start_date.timestamp() * 1000)
        end_time_ms = int(end_date.timestamp() * 1000)

        # Build query parameters
        query_params = {
            "logId": f"quality-sync-{int(time.time() * 1000)}",
            "robotNames": device_ids or [],
            "startTime": start_time_ms,
            "endTime": end_time_ms,
            "pageNumber": 1,
            "pageSize": 10000,  # Adjust as needed
            "companyId": company_id,
            "filterEmptyWeldingImgs":"0",
            "seamQualityEval":"0",
            "evalResult":"1"}


        # Build request payload
        current_timestamp = int(time.time() * 1000)
        data = {
            "params": json.dumps(query_params, separators=(",", ":")),
            "timestamp": current_timestamp,
            "sign": "3c6d322327461cd8101bfca159ca8ed4",  # Should be dynamic in production
            "x-device-id": "f0f72950-6dcf-4fd5-830a-826d75dd0117",
        }

        try:
            url = HOST + QUERY_MANUAL
            response = requests.post(url, json=data, headers=HEADERS)
            response.raise_for_status()
            return response.json()

        except Exception as e:
            print(f"[ERROR] Failed to fetch quality data: {e}")
            return None

    def sync_quality_data(
        self,
        company_id: int,
        start_date: datetime,
        end_date: datetime,
        device_ids: Optional[List[str]] = None
    ) -> int:
        """Main sync method: fetch and store quality data"""

        print(f"[SYNC] Syncing quality data for company {company_id}")
        print(f"[EMOJI] Date range: {start_date} to {end_date}")
        if device_ids:
            print(f"[EMOJI] Devices: {device_ids}")

        api_response = self.fetch_quality_data(company_id, start_date, end_date, device_ids)

        if api_response:
            return self.store_quality_data(api_response)
        else:
            return 0

    def close(self):
        """Close database connection"""
        self.db.close()


if __name__ == '__main__':
    from datetime import datetime, timedelta

    # Initialize the service
    service = QualityDataService()

    # Define test date range (last 7 days)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=17)

    print("=" * 60)
    print("Quality Service Test Examples")
    print("=" * 60)

    # Example 1: Sync quality data for a specific company and date range
    print("\n--- Example 1: Sync Quality Data ---")
    try:
        records = service.sync_quality_data(
            company_id=2,
            start_date=start_date,
            end_date=end_date
        )
        print(f"[OK] Stored {records} quality records")
    except Exception as e:
        print(f"[ERROR] Error: {e}")

    # Example 2: Get quality statistics for a specific robot
    print("\n--- Example 2: Get Robot Quality Stats ---")
    try:
        stats = service.get_quality_stats(
            robot_name="A1-47",
            start_date=start_date,
            end_date=end_date
        )
        print(f"Robot: {stats['robot_name']}")
        print(f"Total Seams: {stats['total_seams']}")
        print(f"Defect Rate: {stats['defect_rate']}%")
        print(f"Manual Interventions: {stats['manual_interventions']}")
        print("Defects by Type:")
        for defect_type, count in stats['defects_by_type'].items():
            print(f"  - {defect_type}: {count}")
    except Exception as e:
        print(f"[ERROR] Error: {e}")

    # Example 3: Sync data for specific devices only
    print("\n--- Example 3: Sync Specific Devices ---")
    try:
        records = service.sync_quality_data(
            company_id=2,
            start_date=start_date,
            end_date=end_date,
            device_ids=["A1-47", "A1-48", "A1-49"]
        )
        print(f"[OK] Stored {records} quality records for specific devices")
    except Exception as e:
        print(f"[ERROR] Error: {e}")


    # Example 5: Fetch and inspect raw API response
    print("\n--- Example 5: Fetch Raw API Data ---")
    try:
        response = service.fetch_quality_data(
            company_id=2,
            start_date=start_date,
            end_date=end_date,
            device_ids=["A1-47"]
        )
        if response and response.get('code') == 200:
            data = response.get('data', {})
            print(f"Response Code: {response['code']}")
            print(f"Total Count: {data.get('totalCount', 'N/A')}")
            print(f"Current Page: {data.get('currentPage', 'N/A')}")
            print(f"Total Pages: {data.get('totalPage', 'N/A')}")

            records = data.get('manualInfoResultList', [])
            if records:
                first_record = records[0]
                print(f"\nFirst Record Sample:")
                print(f"  - Robot: {first_record.get('robotName')}")
                print(f"  - Record Tag: {first_record.get('recordTag')}")
                print(f"  - Eval Result Type: {first_record.get('evalResultType')}")
                print(f"  - Number of Welding Seams: {len(first_record.get('weldingSeamsList', []))}")
        else:
            print("[ERROR] Failed to fetch data from API")
            print(f"Response: {response}")
    except Exception as e:
        print(f"[ERROR] Error: {e}")

    # Close the service
    service.close()
    print("\n" + "=" * 60)
    print("Test completed!")
    print("=" * 60)

