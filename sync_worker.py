import os
from datetime import datetime, timedelta
from database import SessionLocal, engine
from models import Base, WeldingTask, SyncLog
from retrive_rail_reliability_data import CaseParser, query_loki_by_service_device  # Import your original code

Base.metadata.create_all(bind=engine)

def batch_sync(device_id, sync_date):
    db = SessionLocal()
    # Check if already synced
    already_synced = db.query(SyncLog).filter_by(device_id=device_id, sync_date=sync_date).first()
    if already_synced:
        print(f"{device_id} for date {sync_date} already synced")
        return

    print(f"[SYNC] Syncing {device_id} for {sync_date}...")

    try:
        print("Download")# 1. Download
        log_file = query_loki_by_service_device("welding", device_id, sync_date.strftime("%Y-%m-%d"))

        print("Parse if file is not empty")# 2. Parse if file is not empty
        if os.path.exists(log_file) and os.path.getsize(log_file) > 0:
            parser = CaseParser(log_file, device_id)
            parser.run()

            print("Insert Records") # 3. Insert Records
            for wid, data in parser.welding_records.items():
                # Avoid duplicates
                if not db.query(WeldingTask).filter_by(welding_id=wid).first():
                    import json

                    def convert_to_json(value):
                        if value is None:
                            return None
                        if isinstance(value, (list, tuple, dict)):
                            return json.dumps(value, ensure_ascii=False)
                        return str(value) if value is not None else None

                    # Fix welding_result_records if it's a list with single item
                    welding_result = data.get('welding_result_records')
                    if isinstance(welding_result, list) and len(welding_result) == 1:
                        welding_result = welding_result[0]

                    task = WeldingTask(
                        welding_id=wid,
                        device_id=device_id,
                        device_type=data.get('device_type'),
                        welding_date=sync_date,
                        run_type=data.get('run_type'),
                        seam_length=data.get('seam_length'),
                        welding_position=data.get('welding_position'),
                        procedure_name=convert_to_json(data.get('procedure_name')),
                        task_welding_result=str(data.get('task_welding_result', '')),
                        welding_result_records=convert_to_json(welding_result),
                        error_class=convert_to_json(data.get('error_class')),
                        tip_message=convert_to_json(data.get('tip_message')),
                        result_message_records=convert_to_json(data.get('result_message_records')),
                        seam_end_message=convert_to_json(data.get('seam_end_message')),
                        retry_count=data.get('retry_count'),
                        poses_valid=data.get('poses_valid'),
                        start_point=convert_to_json(data.get('start_point')),
                        start_point_distance=data.get('start_point_distance'),
                        start_point_orientation=convert_to_json(data.get('start_point_orientation')),
                        end_point=convert_to_json(data.get('end_point')),
                        end_point_distance=data.get('end_point_distance'),
                        end_point_orientation=convert_to_json(data.get('end_point_orientation')),
                        robot_position=str(data.get('robot_position', '')),
                        process_name=convert_to_json(data.get('process_name'))
                    )
                    db.add(task)

        # Mark as synced even if no logs found to avoid re-checking
        db.add(SyncLog(device_id=device_id, sync_date=sync_date))
        db.commit()

    except Exception as e:
        # Handle encoding errors and other exceptions
        error_msg = str(e).encode('gbk', errors='replace').decode('gbk')
        print(f"[ERROR] Error on {device_id}: {error_msg}")
        db.rollback()
    db.close()


def update_run_type_migration():
    db = SessionLocal()
    devices = [f"A1-{i}" for i in range(1, 51)]

    # Define where your logs are stored locally
    # Adjust this path to match your local setup

    for i in range(90):
        target_date = (datetime.now() - timedelta(days=i)).date()
        date_str = target_date.strftime("%Y-%m-%d")

        for hid in devices:
            log_base_path = os.path.join(r"C:/Users/yinch/Documents/loki_tool/data/welding",hid)
            log_file = os.path.join(log_base_path, f"{date_str}.log")
            print(log_file)

            if os.path.exists(log_file) and os.path.getsize(log_file) > 0:
                print(f"[UPDATE] Updating run_type from file: {log_file}")
                try:
                    parser = CaseParser(log_file, hid)
                    parser.run()

                    for wid, data in parser.welding_records.items():
                        new_run_type = data.get('run_type')

                        # Use an UPDATE statement directly for speed
                        db.query(WeldingTask). \
                            filter(WeldingTask.welding_id == wid). \
                            update({"run_type": new_run_type})

                    # Commit once per device/day to keep DB healthy
                    db.commit()
                except Exception as e:
                    print(f"[ERROR] Error updating {hid} on {date_str}: {e}")
                    db.rollback()
            else:
                # Optional: log if file is missing
                continue

    db.close()
    print("[DONE] Run-type migration complete.")

if __name__ == "__main__":
    devices = [f"A1-{i}" for i in range(1, 51)]
    time_interval = 6
    for i in range(time_interval):
        target_date = (datetime.now() - timedelta(days=i)).date()
        for hid in devices:
            batch_sync(hid, target_date)
    # update_run_type_migration()