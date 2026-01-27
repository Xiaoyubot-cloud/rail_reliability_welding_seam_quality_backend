#!/usr/bin/env python3
from database import SessionLocal
from welding_combined_model import WeldingQualityCombined
from datetime import datetime

db = SessionLocal()

# Check Oct 31 data
oct31_start = datetime(2025, 10, 31, 0, 0, 0)
oct31_end = datetime(2025, 10, 31, 23, 59, 59)

print("Checking for data on October 31, 2025...")
print(f"Date range: {oct31_start} to {oct31_end}")
print()

# Count total records on Oct 31
total_oct31 = db.query(WeldingQualityCombined).filter(
    WeldingQualityCombined.record_time >= oct31_start,
    WeldingQualityCombined.record_time <= oct31_end
).count()

print(f"Total records on Oct 31: {total_oct31}")
print()

if total_oct31 == 0:
    print("NO DATA FOUND on Oct 31, 2025")
    print()
    print("Checking date range in database...")
    from sqlalchemy import func
    earliest = db.query(func.min(WeldingQualityCombined.record_time)).scalar()
    latest = db.query(func.max(WeldingQualityCombined.record_time)).scalar()
    print(f"Earliest record: {earliest}")
    print(f"Latest record: {latest}")
else:
    print("✓ Data found on Oct 31!")
    print()
    print("Records by company:")
    companies = db.query(
        WeldingQualityCombined.company_id,
        func.count(WeldingQualityCombined.id)
    ).filter(
        WeldingQualityCombined.record_time >= oct31_start,
        WeldingQualityCombined.record_time <= oct31_end
    ).group_by(WeldingQualityCombined.company_id).all()

    for company_id, count in companies:
        print(f"  Company {company_id}: {count} records")

    print()
    print("Records by device:")
    devices = db.query(
        WeldingQualityCombined.robot_name,
        WeldingQualityCombined.device_type,
        func.count(WeldingQualityCombined.id)
    ).filter(
        WeldingQualityCombined.record_time >= oct31_start,
        WeldingQualityCombined.record_time <= oct31_end
    ).group_by(
        WeldingQualityCombined.robot_name,
        WeldingQualityCombined.device_type
    ).all()

    for robot_name, device_type, count in devices:
        print(f"  {robot_name} ({device_type}): {count} records")

db.close()