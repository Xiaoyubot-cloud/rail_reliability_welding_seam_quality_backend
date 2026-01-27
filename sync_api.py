from flask import Blueprint, jsonify, request, Response
from datetime import datetime, timedelta, date
import logging
import json
import time
import hashlib
import requests
import uuid
from database import SessionLocal
from welding_combined_model import WeldingQualityCombined, QualitySyncLog
from sqlalchemy import text

sync_bp = Blueprint('sync', __name__, url_prefix='/api/sync')
logger = logging.getLogger(__name__)

# API Configuration from retrieve_welding_quality_data.py
API_HOST = "https://gateway.xiaoyubot.com"
API_ENDPOINT = "/api.json?action=xiaoyu-api.operation.manual.queryManual"
API_URL = API_HOST + API_ENDPOINT
X_DEVICE_ID = "f0f72950-6dcf-4fd5-830a-826d75dd0117"
AUTH_TOKEN = "Bearer eyJhbGciOiJIUzUxMiJ9.eyJzdWIiOiJ7XCJjb21wYW55SWRcIjoxLFwicGhvbmVcIjpcIjEzMjMxNzMwNjE3XCIsXCJ1c2VyVHlwZVwiOlwieGlhb3l1XCIsXCJ1c2VySWRcIjoyMCxcInVzZXJuYW1lXCI6XCLlkajpk7blt51cIn0iLCJpYXQiOjE3NTE4OTI4MTksImV4cCI6MTgzODI5MjgxOX0.ilPyNjaBv6MqDurr6mpK9iUmqqBdPAv7PzlDquAEEpsmdXu3oIsX5muq3TKLNvM9-SpBcl56tS9XwLXvWTwumQ"
HEADERS = {
    "source": "internal-script",
    "Authorization": AUTH_TOKEN
}

def generate_sign(params, timestamp, device_id):
    """Generate MD5 signature for API authentication"""
    sorted_params = sorted(params.items())
    param_str = '&'.join([f"{k}={v}" for k, v in sorted_params if v is not None])
    sign_str = f"{param_str}{timestamp}{device_id}"
    return hashlib.md5(sign_str.encode('utf-8')).hexdigest()

def fetch_welding_quality_page(params):
    """Fetch a single page of welding quality data"""
    log_id = str(uuid.uuid4())
    api_params = {
        "logId": log_id,
        **params
    }
    timestamp = int(time.time() * 1000)
    sign = generate_sign(api_params, timestamp, X_DEVICE_ID)

    # API expects params as JSON string (from retrieve_welding_quality_data.py)
    data = {
        "params": json.dumps(api_params, separators=(",", ":")),
        "timestamp": timestamp,
        "sign": sign,
        "x-device-id": X_DEVICE_ID
    }

    headers = {
        "Content-Type": "application/json",
        **HEADERS
    }

    try:
        logger.info(f"Fetching page {params.get('pageNumber', 1)}: {params}")
        response = requests.post(API_URL, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        result = response.json()
        logger.debug(f"API Response for page {params.get('pageNumber', 1)}: {json.dumps(result, ensure_ascii=False)[:500]}")
        return result
    except Exception as e:
        logger.error(f"API request failed for page {params.get('pageNumber', 1)}: {e}")
        return None

def check_already_synced(session, company_id, start_date, end_date, filter_empty, seam_quality, eval_result, app_type):
    """Check if this parameter combination has been fully synced"""
    log = session.query(QualitySyncLog).filter_by(
        device_id="ALL_DEVICES",  # Fixed: all devices
        company_id=company_id,
        start_date=start_date,
        end_date=end_date,
        filter_empty_imgs=filter_empty,
        seam_quality_eval=seam_quality,
        eval_result=eval_result,
        app_type=app_type,
        sync_status='completed'
    ).first()
    return log is not None

def update_sync_log(session, company_id, start_date, end_date,
                     filter_empty, seam_quality, eval_result, page_number, total_records, app_type):
    """Update or create sync log entry"""
    # Use a placeholder device_id to avoid NULL constraint issues
    device_id = "ALL_DEVICES"

    log = session.query(QualitySyncLog).filter_by(
        device_id=device_id,
        company_id=company_id,
        start_date=start_date,
        end_date=end_date,
        filter_empty_imgs=filter_empty,
        seam_quality_eval=seam_quality,
        eval_result=eval_result,
        app_type=app_type
    ).first()

    if log:
        log.last_page_synced = page_number
        log.total_records_synced = total_records
        log.updated_at = datetime.utcnow()
    else:
        log = QualitySyncLog(
            device_id=device_id,
            company_id=company_id,
            start_date=start_date,
            end_date=end_date,
            filter_empty_imgs=filter_empty,
            seam_quality_eval=seam_quality,
            eval_result=eval_result,
            last_page_synced=page_number,
            total_records_synced=total_records,
            sync_status='in_progress',
            app_type=app_type
        )
        session.add(log)

    session.commit()
    return log

def parse_and_save_records(session, response_data, app_type):
    """Parse API response and save to welding_quality_combined"""
    logger.info("=== Starting parse_and_save_records ===")

    if not response_data:
        logger.error("API request failed or response not successful")
        return 0

    data = response_data.get("data", {})
    logger.info(f"Response data keys: {data.keys()}")

    records = data.get("manualInfoResultList", [])
    logger.info(f"Using manualInfoResultList, found {len(records)} records")
    if not records:
        records = data.get("list", [])
        logger.info(f"Using list, found {len(records)} records")

    if not records:
        logger.warning("No records found in response")
        return 0

    logger.info(f"Processing {len(records)} wrapper records")
    saved_count = 0
    skipped_count = 0
    error_count = 0

    # Process each wrapper record (which contains weldingSeamsList)
    for wrapper_idx, wrapper_record in enumerate(records):
        try:
            logger.debug(f"Processing wrapper record {wrapper_idx + 1}/{len(records)}")

            # Extract the actual welding records from weldingSeamsList
            welding_records = wrapper_record.get("weldingSeamsList", [])

            if not welding_records:
                logger.debug("No weldingSeamsList found, using wrapper as direct record")
                welding_records = [wrapper_record]

            logger.info(f"Found {len(welding_records)} welding records in wrapper")

            # Process each actual welding record
            for weld_idx, record in enumerate(welding_records):
                try:
                    # Parse record from API response
                    welding_id = record.get("taskId")
                    if not welding_id:
                        logger.warning(f"Record {weld_idx} missing weldingId/taskId: {record}")
                        error_count += 1
                        continue
                    logger.info(f"Processing welding record {weld_idx + 1}/{len(welding_records)}: {welding_id}")

                    # Skip if already exists
                    existing = session.query(WeldingQualityCombined).filter_by(task_id=welding_id).first()
                    if existing:
                        logger.debug(f"Record {welding_id} already exists, skipping")
                        skipped_count += 1
                        continue

                    # Extract fields (matching data_loader.py process_record)
                    create_time = record.get("createTime", 0)
                    logger.debug(f"createTime: {create_time}")

                    # Handle both Unix timestamp and ISO datetime string
                    if create_time:
                        if isinstance(create_time, str):
                            # ISO datetime string (e.g., "2026-01-26T09:31:07.000+00:00")
                            record_time = datetime.fromisoformat(create_time.replace('Z', '+00:00'))
                        else:
                            # Unix timestamp in milliseconds
                            record_time = datetime.fromtimestamp(create_time / 1000)
                    else:
                        record_time = None

                    seam_procedure = record.get("seamProcedureReadableString", "")
                    logger.debug(f"seamProcedureReadableString length: {len(seam_procedure)}")

                    # Determine device type from robot name
                    robot_name = record.get("robotName", "")
                    device_type = get_device_type(robot_name)
                    logger.debug(f"robot_name: {robot_name}, device_type: {device_type}")

                    # Extract welding position
                    welding_position = extract_welding_position(seam_procedure)
                    company_id = wrapper_record.get("companyId")

                    # Extract other fields
                    # print(record)
                    eval_result = wrapper_record.get("evalResult")
                    eval_result_type = wrapper_record.get("evalResultType")
                    welding_type = record.get("weldingType")
                    welding_status = record.get("weldingStatus")
                    error_message = record.get("errorMessage")

                    logger.debug(f"Basic fields: eval_result={eval_result}, welding_type={welding_type}, welding_status={welding_status}")
                    print(f"Basic fields: eval_result={eval_result}, welding_type={welding_type}, welding_status={welding_status}")

                    # Parse seam procedure for additional fields
                    process_name, process_type, connection_type, welding_position, rounding_type, welding_layer = parse_seam_procedure(seam_procedure)

                    logger.debug(f"Parsed procedure fields: process_name={process_name}, process_type={process_type}, "
                               f"connection_type={connection_type}, welding_position={welding_position}, "
                               f"rounding_type={rounding_type}, welding_layer={welding_layer}")
                    print(f"Parsed procedure fields: process_name={process_name}, process_type={process_type}, "
                               f"connection_type={connection_type}, welding_position={welding_position}, "
                               f"rounding_type={rounding_type}, welding_layer={welding_layer}")

                    # Create WeldingQualityCombined record
                    quality_record = WeldingQualityCombined(
                        robot_name=robot_name,
                        device_type=device_type,
                        task_id=welding_id,
                        welding_type=welding_type,
                        welding_status=welding_status,
                        error_message=error_message,
                        seam_procedure_readable_string=seam_procedure,
                        process_name=process_name,
                        process_type=process_type,
                        connection_type=connection_type,
                        welding_position=welding_position,
                        rounding_type=rounding_type,
                        welding_layer=welding_layer,
                        company_id=company_id,
                        record_time=record_time,
                        eval_result=eval_result,
                        eval_result_type=eval_result_type,
                    )
                    logger.debug(f"Created Quality record for welding_id={welding_id}")

                    session.add(quality_record)
                    saved_count += 1

                    # Commit every 50 records to avoid building up a huge transaction
                    if saved_count % 50 == 0:
                        logger.info(f"Intermediate commit: {saved_count} records so far...")
                        session.commit()

                except Exception as e:
                    logger.error(f"Error parsing welding record {weld_idx}: {e}", exc_info=True)
                    error_count += 1
                    continue

        except Exception as e:
            logger.error(f"Error processing wrapper record {wrapper_idx}: {e}", exc_info=True)
            error_count += 1
            continue

    # Final commit
    if saved_count > 0:
        logger.info(f"Final commit: {saved_count} records total")
        try:
            session.commit()
            logger.info("Commit successful!")
        except Exception as e:
            logger.error(f"Commit failed: {e}", exc_info=True)
            session.rollback()
    else:
        logger.info(f"No records to save. Skipped: {skipped_count}, Errors: {error_count}")

    logger.info(f"=== parse_and_save_records completed: saved={saved_count}, skipped={skipped_count}, errors={error_count} ===")
    return saved_count

def get_device_type(robot_name):
    """Determine device type from robot name"""
    if not robot_name:
        return None
    try:
        device_types = {
            # ur7e 系列
            "A1-3": "ur7e", "A1-6": "ur7e", "A1-9": "ur7e", "A1-8": "ur7e",
            "A1-17": "ur7e", "A1-13": "ur7e", "A1-18": "ur7e", "A1-23": "ur7e",
            "A1-29": "ur7e", "A1-22": "ur7e", "A1-30": "ur7e", "A1-27": "ur7e",
            "A1-33": "ur7e", "A1-25": "ur7e", "A1-24": "ur7e", "A1-26": "ur7e",

            # ur12e 系列
            "A1-32": "ur12e", "A1-34": "ur12e", "A1-35": "ur12e", "A1-28": "ur12e",
            "A1-41": "ur12e", "A1-51": "ur12e", "A1-36": "ur12e", "A1-42": "ur12e",
            "A1-44": "ur12e", "A1-47": "ur12e", "A1-48": "ur12e", "A1-49": "ur12e"
        }

        return "UR7e" if device_types.get(robot_name) == "ur7e" else "UR12e"
    except:
        pass
    return None

def extract_welding_position(seam_procedure):
    """Extract welding position from seam procedure string"""
    if not seam_procedure:
        return None
    if "横焊" in seam_procedure:
        return "横焊"
    elif "立焊" in seam_procedure:
        return "立焊"
    return None

def parse_seam_procedure(seam_procedure):
    """Parse seam procedure string for additional fields"""
    if not seam_procedure:
        return None, None, None, None, None

    import re

    process_name = None
    process_type = None
    connection_type = None
    welding_position = None
    rounding_type = None
    welding_layer = None

    try:
        # Extract 名称 (name) for base process_name
        name_match = re.search(r'名称[:：]\s*([^,，\n}+]+)', seam_procedure)
        if name_match:
            base_name = name_match.group(1).strip()

            # Extract 类别 (category) for thickness and type
            # The category field contains values like "标准, 10mm" and continues until the next field
            category_match = re.search(r'类别[:：]\s*([^焊接层数]+)', seam_procedure)
            thickness = ""
            if category_match:
                category_str = category_match.group(1).strip()
                # Remove trailing commas and spaces
                category_str = category_str.rstrip(', ')
                # Extract thickness from category (e.g., "10mm" from "标准, 10mm")
                thickness_match = re.search(r'(\d+)\s*mm', category_str)
                if thickness_match:
                    thickness = f"-焊脚{thickness_match.group(1)}"
                # Extract process_type (first part before comma or space)
                type_match = re.search(r'^([^,，\s]+)', category_str)
                if type_match:
                    process_type = type_match.group(1).strip()

            # Build process_name
            process_name = f"{base_name}{thickness}"

        # Extract connection type and welding position from the string
        # Look for patterns like "角接" and "立焊"
        connection_types = ['角接', '对接', '搭接', 'T型接']
        for conn_type in connection_types:
            if conn_type in seam_procedure:
                connection_type = conn_type
                break

        welding_positions = ['平焊', '横焊', '立焊', '仰焊']
        for position in welding_positions:
            if position in seam_procedure:
                welding_position = position
                break

        # Extract rounding type from 前包角 and 后包角
        front_corner_match = re.search(r'前包角[:：]\s*([^,，\n}+]+)', seam_procedure)
        back_corner_match = re.search(r'后包角[:：]\s*([^,，\n}+]+)', seam_procedure)

        front_value = front_corner_match.group(1).strip() if front_corner_match else None
        back_value = back_corner_match.group(1).strip() if back_corner_match else None

        # Determine rounding type
        if front_value and front_value != '无' and back_value and back_value != '无':
            rounding_type = '前后包角'
        elif front_value and front_value != '无':
            rounding_type = '前包角'
        elif back_value and back_value != '无':
            rounding_type = '后包角'
        elif (front_value == '无' or not front_value) and (back_value == '无' or not back_value):
            rounding_type = '无包角'

        # Extract welding layer from 焊接层数 and 焊接道数
        layers_match = re.search(r'焊接层数[:：]\s*(\d+)', seam_procedure)
        tracks_match = re.search(r'焊接道数[:：]\s*(\d+)', seam_procedure)

        layer_value = int(layers_match.group(1)) if layers_match else None
        track_value = int(tracks_match.group(1)) if tracks_match else None

        if layer_value == 1 and track_value == 1:
            welding_layer = '单层单道'
        elif layer_value and layer_value != 1 and track_value and track_value != 1:
            welding_layer = '多层多道'

    except Exception as e:
        logger.error(f"Error parsing seam procedure: {e}")

    return process_name, process_type, connection_type, welding_position, rounding_type, welding_layer

@sync_bp.route('/welding-seam-sync', methods=['POST'])
def start_welding_seam_sync():
    """Start welding seam sync with fixed parameters using retrieve_welding_quality_data.py structure"""
    try:
        request_data = request.get_json() or {}
        start_date_str = request_data.get('start_date')
        end_date_str = request_data.get('end_date')
        app_type = request_data.get('app_type', 'welding_seam')

        if not start_date_str or not end_date_str:
            return jsonify({"success": False, "error": "start_date and end_date required"}), 400

        # Fixed parameters
        company_id = 0
        start_date = datetime.fromisoformat(start_date_str)
        end_date = datetime.fromisoformat(end_date_str)
        # Set end_date to end of day (23:59:59) to include full day range
        end_date = end_date.replace(hour=23, minute=59, second=59, microsecond=999999)
        start_time = int(start_date.timestamp() * 1000)
        end_time = int(end_date.timestamp() * 1000)

        # Debug logging
        logger.info(f"Sync parameters: start_date={start_date_str} ({start_time}), end_date={end_date_str} ({end_time})")

        def generate_sync_progress():
            # Fixed: Single combination with filterEmptyWeldingImgs: 0 and 1
            total_combinations = 2  # Only 2 combinations: filter=0 and filter=1
            current_combination = 0
            total_saved = 0

            yield f"data: {json.dumps({'progress': 0, 'message': 'Starting welding seam sync...', 'total': total_combinations})}\n\n"
            time.sleep(0.5)

            # Fixed company_id = 0 and empty robotNames = all devices
            company_id = 0

            # Only filterEmptyWeldingImgs varies: 0 and 1
            for filter_empty in [0, 1]:
                # Check if already synced
                session = SessionLocal()
                already_synced = check_already_synced(
                    session, company_id,
                    start_date.date(), end_date.date(),
                    filter_empty, 0, 0, app_type  # seam_quality=0, eval_result=0 (fixed)
                )
                session.close()

                if already_synced:
                    current_combination += 1
                    progress = int((current_combination / total_combinations) * 100)
                    msg = f"[SKIPPED] Already synced: filter={filter_empty}"
                    yield f"data: {json.dumps({'progress': progress, 'message': msg, 'current': current_combination, 'total': total_combinations})}\n\n"
                    continue

                current_combination += 1
                progress = int((current_combination / total_combinations) * 100)
                msg = f"Syncing with filter={filter_empty}, quality=0, eval=0"
                yield f"data: {json.dumps({'progress': progress, 'message': msg, 'current': current_combination, 'total': total_combinations})}\n\n"

                page_number = 1
                page_saved = 0

                # API parameters from retrieve_welding_quality_data.py
                api_params = {
                    "robotNames": [],  # Empty array = all devices
                    "startTime": start_time,
                    "endTime": end_time,
                    "pageNumber": page_number,
                    "pageSize": 10,
                    "companyId": company_id,
                    "filterEmptyWeldingImgs": str(filter_empty),
                    "seamQualityEval": "0",  # Fixed
                    "evalResult": "0"        # Fixed
                }

                while True:
                    logger.info(f"=== Fetching page {page_number} ===")
                    saved = 0  # Initialize saved for this iteration

                    # Update page number in params
                    api_params["pageNumber"] = page_number

                    # Fetch data using retrieve_welding_quality_data.py structure
                    response = fetch_welding_quality_page(api_params)
                    if not response:
                        logger.warning(f"No response for page {page_number}, breaking")
                        break

                    data = response.get("data", {})
                    records = data.get("manualInfoResultList", [])
                    total_pages = data.get("totalPage", 1)
                    total_count = data.get("totalCount", 0)

                    logger.info(f"Page {page_number}/{total_pages}: {len(records)} wrapper records, {total_count} total count")

                    if not records:
                        logger.info("No records in response, breaking")
                        break

                    # Parse and save records using data_loader.py logic
                    session = SessionLocal()
                    try:
                        saved = parse_and_save_records(session, response, app_type)
                        logger.info(f"Page {page_number}: saved {saved} records")

                        # Update sync log
                        update_sync_log(
                            session, company_id,
                            start_date.date(), end_date.date(),
                            filter_empty, 0, 0,  # seam_quality=0, eval_result=0 (fixed)
                            page_number, saved, app_type
                        )

                    except Exception as e:
                        logger.error(f"Error parsing and saving records: {e}", exc_info=True)
                        saved = 0
                    finally:
                        session.close()

                    page_saved += saved
                    total_saved += saved

                    logger.info(f"Page {page_number} complete. Saved: {saved}, Running total: {total_saved}")

                    if page_number >= total_pages:
                        logger.info(f"Reached last page ({page_number} >= {total_pages})")
                        # Mark as completed
                        session = SessionLocal()
                        try:
                            log = session.query(QualitySyncLog).filter_by(
                                device_id=None,
                                company_id=company_id,
                                start_date=start_date.date(),
                                end_date=end_date.date(),
                                filter_empty_imgs=filter_empty,
                                seam_quality_eval=0,
                                eval_result=0,
                                app_type=app_type
                            ).first()
                            if log:
                                log.sync_status = 'completed'
                                session.commit()
                                logger.info(f"Marked sync as completed for filter={filter_empty}")
                        except Exception as e:
                            logger.error(f"Error marking sync as completed: {e}", exc_info=True)
                        finally:
                            session.close()
                        break

                    page_number += 1
                    time.sleep(0.2)

                page_saved += saved
                total_saved += saved

                logger.info(f"=== Completed all pages for filter={filter_empty}. Total saved: {total_saved} ===")

            yield f"data: {json.dumps({'progress': 100, 'message': f'Sync complete! Saved: {total_saved}', 'completed': True, 'total_saved': total_saved})}\n\n"

        return Response(generate_sync_progress(), mimetype='text/event-stream')

    except Exception as e:
        logger.error(f"Error: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
