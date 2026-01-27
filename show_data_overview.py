#!/usr/bin/env python3
"""
Shows what data exists in each table to help understand the data structure
"""
from database import SessionLocal
from welding_combined_model import WeldingQualityCombined, QualitySyncLog
from sqlalchemy import func
from datetime import datetime

# Create database sessions
db = SessionLocal()

try:
    print("=" * 80)
    print("WELDING QUALITY COMBINED TABLE (Welding Seam Data)")
    print("=" * 80)

    # Get date range
    date_range = db.query(
        func.min(WeldingQualityCombined.record_time),
        func.max(WeldingQualityCombined.record_time)
    ).first()

    print(f"Date Range: {date_range[0]} to {date_range[1]}")

    # Count by company
    print("\nRecords by Company:")
    companies = db.query(
        WeldingQualityCombined.company_id,
        func.count(WeldingQualityCombined.id)
    ).group_by(WeldingQualityCombined.company_id).all()

    total = 0
    for company_id, count in sorted(companies):
        print(f"  Company {company_id}: {count} records")
        total += count
    print(f"  TOTAL: {total} records")

    # Count by device type
    print("\nRecords by Device Type:")
    device_types = db.query(
        WeldingQualityCombined.device_type,
        func.count(WeldingQualityCombined.id)
    ).group_by(WeldingQualityCombined.device_type).all()

    for device_type, count in device_types:
        print(f"  {device_type}: {count} records")

    # Count by robot name
    print("\nRecords by Robot Name:")
    robots = db.query(
        WeldingQualityCombined.robot_name,
        func.count(WeldingQualityCombined.id)
    ).group_by(WeldingQualityCombined.robot_name).all()

    for robot_name, count in robots:
        device_type = db.query(WeldingQualityCombined.device_type).filter(
            WeldingQualityCombined.robot_name == robot_name
        ).first()
        print(f"  {robot_name} ({device_type[0] if device_type else 'Unknown'}): {count} records")

    # Count by welding position
    print("\nRecords by Welding Position:")
    positions = db.query(
        WeldingQualityCombined.welding_position,
        func.count(WeldingQualityCombined.id)
    ).group_by(WeldingQualityCombined.welding_position).all()

    for position, count in positions:
        print(f"  {position if position else 'NULL'}: {count} records")

    print("\n" + "=" * 80)
    print("QUALITY SYNC LOGS")
    print("=" * 80)

    sync_logs = db.query(QualitySyncLog).all()
    print(f"Total Sync Logs: {len(sync_logs)}")

    print("\nRecent Syncs:")
    for log in sync_logs[-5:]:  # Show last 5
        print(f"  {log.app_type}: {log.start_date} to {log.end_date} "
              f"(Company: {log.company_id}, Filter: {log.filter_empty_imgs}, "
              f"Status: {log.sync_status})")

    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"""
For Welding Seam Quality Frontend:
- Use endpoint: /api/welding-devices
- Devices available: {len(robots)}
- Company IDs with data: {[c[0] for c in companies]}
- Default company filter: None (queries all)
- Device types: {[dt[0] for dt in device_types]}

For Rail Reliability Frontend:
- Use endpoint: /api/devices
- Queries table: welding_tasks
- 50 devices (A1-1 through A1-51)
""")

finally:
    db.close()
