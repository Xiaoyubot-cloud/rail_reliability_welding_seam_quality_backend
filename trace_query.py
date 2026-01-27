#!/usr/bin/env python3
"""
Trace the exact query from frontend to database
"""
from database import SessionLocal
from welding_combined_model import WeldingQualityCombined
from sqlalchemy import func
from datetime import datetime

db = SessionLocal()

print("=" * 70)
print("TRACING QUERY: Nov 1, All Companies, All Devices")
print("=" * 70)
print()

# Simulate frontend query
start_date = datetime(2025, 11, 1, 0, 0, 0)
end_date = datetime(2025, 11, 1, 23, 59, 59)
company_ids = []  # Empty = all companies
device_ids = []   # Empty = all devices

print(f"Start Date: {start_date}")
print(f"End Date: {end_date}")
print(f"Company IDs: {company_ids} (empty = all)")
print(f"Device IDs: {device_ids} (empty = all)")
print()

# Build exact same query as API
query = db.query(WeldingQualityCombined).filter(
    WeldingQualityCombined.record_time >= start_date,
    WeldingQualityCombined.record_time <= end_date,
    WeldingQualityCombined.welding_position.isnot(None)
)

# Add company filter if not empty
if company_ids:
    query = query.filter(WeldingQualityCombined.company_id.in_(company_ids))

# Add device filter if not empty
if device_ids:
    query = query.filter(WeldingQualityCombined.robot_name.in_(device_ids))

# Execute query
results = query.all()

print(f"Query returned: {len(results)} records")
print()

if len(results) > 0:
    print("Sample records:")
    for i, record in enumerate(results[:3], 1):
        print(f"  {i}. {record.task_id} | {record.robot_name} | Company {record.company_id} | {record.welding_position} | {record.record_time}")
else:
    print("❌ NO RECORDS FOUND")
    print()
    print("Checking what filters removed them...")

    # Check without welding_position filter
    query_no_position = db.query(WeldingQualityCombined).filter(
        WeldingQualityCombined.record_time >= start_date,
        WeldingQualityCombined.record_time <= end_date
    )
    if company_ids:
        query_no_position = query_no_position.filter(WeldingQualityCombined.company_id.in_(company_ids))
    if device_ids:
        query_no_position = query_no_position.filter(WeldingQualityCombined.robot_name.in_(device_ids))

    without_position = query_no_position.count()
    print(f"Records without welding_position filter: {without_position}")

    if without_position > 0:
        print("Issue: welding_position IS NULL for these records")
    else:
        print("Issue: No records match the date range at all")

print()
print("=" * 70)
print("Summary:")
print(f"  - Date range: {start_date} to {end_date}")
print(f"  - Company filter: {'ALL' if not company_ids else company_ids}")
print(f"  - Device filter: {'ALL' if not device_ids else device_ids}")
print(f"  - Results: {len(results)} records")

# Check what data actually exists
total_nov1 = db.query(WeldingQualityCombined).filter(
    WeldingQualityCombined.record_time >= start_date,
    WeldingQualityCombined.record_time <= end_date
).count()

print(f"  - Total records on Nov 1 (no filters): {total_nov1}")
print(f"  - Records with NULL welding_position: {total_nov1 - len(results)}")

# Check raw data
raw_data = db.query(WeldingQualityCombined).filter(
    WeldingQualityCombined.record_time >= start_date,
    WeldingQualityCombined.record_time <= end_date
).all()

print()
print("Raw data sample (first 3 without welding_position filter):")
for i, rec in enumerate(raw_data[:3], 1):
    print(f"  {i}. task_id={rec.task_id} robot={rec.robot_name} company={rec.company_id} position={rec.welding_position} time={rec.record_time}")

db.close()
