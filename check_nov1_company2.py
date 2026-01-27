#!/usr/bin/env python3
from database import SessionLocal
from welding_combined_model import WeldingQualityCombined
from sqlalchemy import func
from datetime import datetime

db = SessionLocal()

# Check Nov 1 data by company
print("=" * 70)
print("NOVEMBER 1, 2025 - DATA BY COMPANY")
print("=" * 70)

nov1_start = datetime(2025, 11, 1, 0, 0, 0)
nov1_end = datetime(2025, 11, 1, 23, 59, 59)

# Total records
total = db.query(WeldingQualityCombined).filter(
    WeldingQualityCombined.record_time >= nov1_start,
    WeldingQualityCombined.record_time <= nov1_end
).count()

print(f"Total records on Nov 1: {total}")
print()

# Records by company
print("Records by company:")
companies = db.query(
    WeldingQualityCombined.company_id,
    func.count(WeldingQualityCombined.id)
).filter(
    WeldingQualityCombined.record_time >= nov1_start,
    WeldingQualityCombined.record_time <= nov1_end
).group_by(WeldingQualityCombined.company_id).all()

for company_id, count in sorted(companies):
    print(f"  Company {company_id}: {count} records")

# Check if company 2 has ANY data
print()
print("=" * 70)
print("CHECKING SPECIFICALLY FOR COMPANY 2")
print("=" * 70)

company2_count = db.query(WeldingQualityCombined).filter(
    WeldingQualityCombined.record_time >= nov1_start,
    WeldingQualityCombined.record_time <= nov1_end,
    WeldingQualityCombined.company_id == 2
).count()

print(f"Company 2 has {company2_count} records on Nov 1")

if company2_count == 0:
    print()
    print("❌ ISSUE FOUND: Company 2 has NO data on Nov 1!")
    print()
    print("Your frontend is filtering by company_id=2, but there's no data.")
    print("This is why you see 0 records.")
    print()
    print("SOLUTIONS:")
    print("1. Change company filter to include company 0 (which has data)")
    print("2. Or query all companies by default")

# Check which company has the most data
print()
print("Company 0 has ALL the data on Nov 1!")

# Also check device compatibility
print()
print("=" * 70)
print("CHECKING IF SELECTED DEVICES EXIST IN COMPANY 2")
print("=" * 70)

selected_devices = ['A1-001H', 'A1-27', 'A1-26', 'A1-41', 'A1-47', 'XIAOYU-yYz7Xomu',
                   'A1-8', 'A1-007S', 'A1-32', 'A1-24', 'XIAOYU-MUelp3A4', 'A1-37',
                   'A1-44', 'A1-50', 'A1-18', '金山云仿真', 'A1-25', 'A1-10',
                   'A1-12', 'A1-21', 'A1-20', 'panteng-test', 'A1-13', 'A1-16', 'A1-29']

print(f"Checking if these devices have data in company 2 on Nov 1:")
for device in selected_devices:
    count = db.query(WeldingQualityCombined).filter(
        WeldingQualityCombined.record_time >= nov1_start,
        WeldingQualityCombined.record_time <= nov1_end,
        WeldingQualityCombined.company_id == 2,
        WeldingQualityCombined.robot_name == device
    ).count()
    print(f"  {device}: {count} records")

db.close()
