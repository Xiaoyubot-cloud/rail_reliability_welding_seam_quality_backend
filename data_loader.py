#!/usr/bin/env python
"""
Data Loader - Extract welding quality data from API and store in database
Supports pagination, multiple devices, date ranges, and company IDs
"""

import requests
import json
import time
import sqlite3
import hashlib
import logging
from datetime import datetime, timedelta
from database import SessionLocal
from welding_combined_model import WeldingQualityCombined
from sqlalchemy import text

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class WeldingDataLoader:
    def __init__(self, api_url="http://api.he-pu.cn/rob seam/list"):
        self.api_url = api_url
        self.session = SessionLocal()
        self.device_id = "f0f72950-6dcf-4fd5-830a-826d75dd0117"  # Your device ID

    def generate_sign(self, params, timestamp):
        """Generate MD5 signature for API authentication"""
        # Sort parameters alphabetically
        sorted_params = sorted(params.items())
        param_str = '&'.join([f"{k}={v}" for k, v in sorted_params if v is not None])

        # Create sign string: paramStr + timestamp + x-device-id
        sign_str = f"{param_str}{timestamp}{self.device_id}"

        # Generate MD5 hash
        return hashlib.md5(sign_str.encode('utf-8')).hexdigest()

    def fetch_page(self, device_id, start_time, end_time, company_id, eval_result, filter_empty_imgs, seam_quality_eval, page_number, page_size=50):
        """Fetch a single page of data from API"""
        params = {
            "robotNames": [device_id] if device_id else [],
            "startTime": start_time,
            "endTime": end_time,
            "pageNumber": page_number,
            "pageSize": page_size,
            "companyId": company_id,
            "filterEmptyWeldingImgs": str(filter_empty_imgs),
            "seamQualityEval": str(seam_quality_eval),
            "evalResult": str(eval_result)
        }

        timestamp = int(time.time() * 1000)
        sign = self.generate_sign(params, timestamp)

        headers = {
            "Content-Type": "application/json",
            "x-device-id": self.device_id,
            "timestamp": str(timestamp),
            "sign": sign
        }

        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=params,
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed for {device_id}, page {page_number}: {e}")
            return None

    def process_record(self, record, device_id, company_id):
        """Process a single welding record and extract relevant fields"""
        try:
            # Extract fields from the record
            welding_id = record.get("weldingId")
            robot_name = device_id
            company_id = company_id
            record_time = datetime.fromtimestamp(record.get("createTime", 0) / 1000)

            # Extract welding position from seamProcedureReadableString if available
            seam_procedure = record.get("seamProcedureReadableString", "")
            welding_position = self.extract_welding_position(seam_procedure)

            # Determine device type from robot name
            device_type = self.get_device_type(robot_name)

            # Extract eval result
            eval_result = record.get("evalResult")

            # Extract other fields as needed
            welding_quality = record.get("weldingQuality")
            welding_seam_id = record.get("weldingSeamId")
            welding_project_id = record.get("weldingProjectId")
            workstation_id = record.get("workstationId")

            # Create combined record
            combined_record = {
                "task_id": welding_id,
                "robot_name": robot_name,
                "company_id": company_id,
                "record_time": record_time,
                "welding_position": welding_position,
                "device_type": device_type,
                "eval_result": eval_result,
                "welding_quality": welding_quality,
                "welding_seam_id": welding_seam_id,
                "welding_project_id": welding_project_id,
                "workstation_id": workstation_id,
                "seam_procedure_readable_string": seam_procedure,
                # Add other fields as needed
            }

            return combined_record
        except Exception as e:
            logger.error(f"Error processing record: {e}")
            return None

    def extract_welding_position(self, seam_procedure):
        """Extract welding position from seam procedure string"""
        if not seam_procedure:
            return None

        if "横焊" in seam_procedure:
            return "横焊"
        elif "立焊" in seam_procedure:
            return "立焊"
        return None

    def get_device_type(self, robot_name):
        """Determine device type from robot name"""
        if not robot_name:
            return None

        # Extract number from robot name (e.g., A1-17 -> 17)
        try:
            num = int(robot_name.split('-')[1])
            if 1 <= num <= 25:
                return "UR7E"
            elif 26 <= num <= 51:
                return "UR12E"
        except:
            pass
        return None

    def save_to_database(self, records):
        """Save processed records to database"""
        if not records:
            return 0

        saved_count = 0
        try:
            for record_data in records:
                # Check if record already exists
                existing = self.session.query(WeldingQualityCombined).filter_by(
                    task_id=record_data["task_id"]
                ).first()

                if existing:
                    logger.debug(f"Record {record_data['task_id']} already exists, skipping")
                    continue

                # Create new record
                record = WeldingQualityCombined(**record_data)
                self.session.add(record)
                saved_count += 1

            self.session.commit()
            logger.info(f"Saved {saved_count} new records to database")
            return saved_count

        except Exception as e:
            self.session.rollback()
            logger.error(f"Error saving to database: {e}")
            return 0

    def load_data(self, devices, start_date, end_date, company_ids):
        """
        Main method to load data for multiple devices, date range, and companies

        Args:
            devices: List of device IDs (e.g., ["A1-1", "A1-2", ...])
            start_date: Start date as datetime object
            end_date: End date as datetime object
            company_ids: List of company IDs
        """
        # Convert dates to timestamps (milliseconds)
        start_time = int(start_date.timestamp() * 1000)
        end_time = int(end_date.timestamp() * 1000)

        total_saved = 0

        # Loop through each device
        for device_id in devices:
            logger.info(f"Processing device: {device_id}")

            # Loop through each company
            for company_id in company_ids:
                logger.info(f"  Processing company: {company_id}")

                # Loop through filterEmptyWeldingImgs values 0-2
                for filter_empty in range(3):
                    logger.info(f"    Processing filterEmptyWeldingImgs: {filter_empty}")

                    # Loop through seamQualityEval values 0-2
                    for seam_quality in range(3):
                        logger.info(f"      Processing seamQualityEval: {seam_quality}")

                        # Loop through eval_result values 0-2
                        for eval_result in range(3):
                            logger.info(f"        Processing eval_result: {eval_result}")

                            page_number = 1
                            page_size = 50

                            while True:
                                logger.info(f"          Fetching page {page_number}...")

                                # Fetch page from API
                                response = self.fetch_page(
                                    device_id=device_id,
                                    start_time=start_time,
                                    end_time=end_time,
                                    company_id=company_id,
                                    eval_result=eval_result,
                                    filter_empty_imgs=filter_empty,
                                    seam_quality_eval=seam_quality,
                                    page_number=page_number,
                                    page_size=page_size
                                )

                                if not response or not response.get("success"):
                                    logger.error(f"            API request failed: {response}")
                                    break

                                # Extract data
                                data = response.get("data", {})
                                records = data.get("records", [])
                                total_pages = data.get("pages", 1)
                                total_records = data.get("total", 0)

                                logger.info(f"            Got {len(records)} records (page {page_number}/{total_pages})")

                                if not records:
                                    logger.info("            No more records")
                                    break

                                # Process records
                                processed_records = []
                                for record in records:
                                    processed = self.process_record(record, device_id, company_id)
                                    if processed:
                                        processed_records.append(processed)

                                # Save to database
                                saved = self.save_to_database(processed_records)
                                total_saved += saved

                                # Check if we've reached the last page
                                if page_number >= total_pages:
                                    logger.info("            Reached last page")
                                    break

                                # Move to next page
                                page_number += 1

                                # Add small delay to avoid overwhelming the API
                                time.sleep(0.5)

        logger.info(f"Data loading complete. Total records saved: {total_saved}")
        return total_saved

    def close(self):
        """Close database session"""
        self.session.close()


def main():
    """Example usage"""
    # Initialize loader
    loader = WeldingDataLoader()

    # Define parameters
    devices = [f"A1-{i}" for i in range(52)]  # A1-0 to A1-51
    start_date = datetime(2025, 1, 1)
    end_date = datetime(2025, 1, 31)
    company_ids = [2]  # Your company IDs

    try:
        # Load data
        total = loader.load_data(devices, start_date, end_date, company_ids)
        print(f"Successfully loaded {total} records")
    except KeyboardInterrupt:
        logger.info("Data loading interrupted by user")
    except Exception as e:
        logger.error(f"Data loading failed: {e}")
    finally:
        loader.close()


if __name__ == "__main__":
    main()
