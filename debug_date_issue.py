#!/usr/bin/env python3
"""
Debug date formatting issue in frontend
"""
from datetime import datetime

# Simulate what frontend does
print("=" * 70)
print("DEBUGGING DATE FORMATTING ISSUE")
print("=" * 70)
print()

# Test date: November 1, 2025
user_selected_date = datetime(2025, 11, 1, 0, 0, 0)
print(f"User selected: {user_selected_date}")

# What the frontend formatDate function does
def formatDate_original(date):
    """Original format in your code"""
    year = date.getFullYear()
    month = String(date.getMonth() + 1).padStart(2, '0')
    day = String(date.getDate()).padStart(2, '0')
    return f"{year}-{month}-{day}"

# Python equivalent
year = user_selected_date.year
month = str(user_selected_date.month).zfill(2)
day = str(user_selected_date.day).zfill(2)
formatted = f"{year}-{month}-{day}"
print(f"Formatted date: {formatted}")
print()

# Test timezone issue
print("Testing timezone conversion issues:")
print(f"UTC timestamp: {user_selected_date.timestamp()}")
print()

print("=" * 70)
print("POSSIBLE ISSUES:")
print("=" * 70)
print("1. Frontend timezone conversion subtracts 1 day")
print("2. Date picker returns local date but API expects UTC")
print("3. JavaScript Date object toISOString() converts to UTC")
print()
print("RECOMMENDATION:")
print("Add debug logging in WeldingSeamQualityAnalyzer.js:")
print("  console.log('Sending start_date:', formatDate(startDate))")
print("  console.log('Sending end_date:', formatDate(endDate))")
