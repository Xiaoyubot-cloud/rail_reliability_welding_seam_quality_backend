#!/usr/bin/env python3
"""
Check Flask routes from inside the application
"""
from main import app

print("=" * 70)
print("FLASK REGISTERED ROUTES")
print("=" * 70)
print()

for rule in app.url_map.iter_rules():
    print(f"{rule.rule:50s} {rule.methods}")

print()
print("=" * 70)
print(f"Total routes: {len(list(app.url_map.iter_rules()))}")
print("=" * 70)
