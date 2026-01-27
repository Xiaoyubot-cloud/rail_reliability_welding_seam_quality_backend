from flask import Blueprint, jsonify, request
from datetime import datetime
from database import SessionLocal
from welding_combined_model import WeldingQualityCombined
from sqlalchemy import text
import re
from collections import defaultdict

query_data_bp = Blueprint('query_data', __name__, url_prefix='/api/query-data')

# Device type mapping
DEVICE_TYPES = {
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

@query_data_bp.route('/comprehensive', methods=['GET'])
def get_comprehensive_data():
    """
    Get comprehensive welding data based on filters

    Query parameters:
    - start_date: YYYY-MM-DD
    - end_date: YYYY-MM-DD
    - company_ids: comma-separated integers
    - device_ids: comma-separated strings (optional)
    - device_type: string (optional) - 'ur7e' or 'ur12e'
    """
    try:
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        company_ids_str = request.args.get('company_ids', '')
        device_ids_str = request.args.get('device_ids', '')
        device_type = request.args.get('device_type', '')

        # DEBUG LOGGING
        print(f"[DEBUG] Query called with: start_date={start_date_str}, end_date={end_date_str}")
        print(f"[DEBUG] company_ids_str='{company_ids_str}', device_ids_str='{device_ids_str}'")

        if not all([start_date_str, end_date_str]):
            return jsonify({
                'success': False,
                'error': 'Missing required parameters: start_date, end_date'
            }), 400

        # Parse dates
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        end_date = end_date.replace(hour=23, minute=59, second=59)

        # Parse company IDs - if empty, don't filter by company_id
        if company_ids_str:
            company_ids = [int(c.strip()) for c in company_ids_str.split(',') if c.strip()]
        else:
            company_ids = []  # Empty means no filter

        # Parse device IDs
        device_ids = [d.strip() for d in device_ids_str.split(',') if d.strip()]

        print(f"[DEBUG] Parsed - company_ids: {company_ids}, device_ids: {device_ids}")

        db = SessionLocal()

        # Build base query using combined table
        query = db.query(WeldingQualityCombined).filter(
            WeldingQualityCombined.record_time >= start_date,
            WeldingQualityCombined.record_time <= end_date
        )

        # Add company_id filter if specific companies were requested
        if company_ids:
            query = query.filter(WeldingQualityCombined.company_id.in_(company_ids))
        else:
            # Explicitly skip filter for all companies - some SQLAlchemy versions have issues
            pass

        # Filter out records with missing welding_position (critical for position analysis)
        query = query.filter(WeldingQualityCombined.welding_position.isnot(None))

        # Filter by device IDs if provided (takes precedence over device_type)
        if device_ids:
            query = query.filter(WeldingQualityCombined.robot_name.in_(device_ids))
        elif device_type and device_type in ['ur7e', 'ur12e']:
            # Convert to uppercase to match stored values (UR7e, UR12e)
            query = query.filter(WeldingQualityCombined.device_type == device_type.upper())
        else:
            # Explicitly skip filter for all devices - some SQLAlchemy versions have issues
            pass

        # DEBUG: Print the actual SQL query
        print(f"[DEBUG] SQL Query: {str(query.statement)}")
        print(f"[DEBUG] Query parameters: start_date={start_date}, end_date={end_date}")

        results = query.all()
        print(f"[DEBUG] Query returned {len(results)} records")
        if len(results) == 0:
            # Debug: Check what data exists in the date range without other filters
            debug_query = db.query(WeldingQualityCombined).filter(
                WeldingQualityCombined.record_time >= start_date,
                WeldingQualityCombined.record_time <= end_date
            )
            debug_count = debug_query.count()
            print(f"[DEBUG] Records in date range (no other filters): {debug_count}")

            # Check if welding_position filter is the issue
            if debug_count > 0:
                debug_query_no_position = db.query(WeldingQualityCombined).filter(
                    WeldingQualityCombined.record_time >= start_date,
                    WeldingQualityCombined.record_time <= end_date
                )
                # Get sample records
                sample_records = debug_query_no_position.limit(3).all()
                print(f"[DEBUG] Sample records without welding_position filter:")
                for i, rec in enumerate(sample_records, 1):
                    print(f"  {i}. task_id={rec.task_id}, robot_name={rec.robot_name}, company_id={rec.company_id}, position={rec.welding_position}, time={rec.record_time}")

        print(f"[DEBUG] Final query returned {len(results)} records")

        # Initialize statistics dictionaries
        position_stats = defaultdict(lambda: {
            'total': 0,
            'qualified': 0,
            'unqualified': 0,
            'qualified_rate': 0.0
        })

        location_stats = defaultdict(lambda: {
            'total': 0,
            'qualified': 0,
            'unqualified': 0,
            'qualified_rate': 0.0
        })

        combined_stats = defaultdict(lambda: {
            'total': 0,
            'qualified': 0,
            'unqualified': 0,
            'qualified_rate': 0.0
        })

        corner_stats = defaultdict(lambda: {
            'total': 0,
            'qualified': 0,
            'unqualified': 0,
            'qualified_rate': 0.0
        })

        layer_stats = defaultdict(lambda: {
            'total': 0,
            'qualified': 0,
            'unqualified': 0,
            'qualified_rate': 0.0
        })

        # Raw data for export
        raw_data = []

        # Process results
        for record in results:
            # Directly use the new columns
            position = record.welding_position or '未知'
            location = record.device_type  # device_type already stores UR7e/UR12e
            combined_key = f"{position}_{location}" if location else position
            corner_category = record.rounding_type or '未知'
            layer_category = record.welding_layer or '未知'

            # eval_result: 1 = qualified, 2 = unqualified
            is_qualified = record.eval_result == 1

            # Update position stats
            position_stats[position]['total'] += 1
            if is_qualified:
                position_stats[position]['qualified'] += 1
            else:
                position_stats[position]['unqualified'] += 1

            # Update location stats
            if location:
                location_stats[location]['total'] += 1
                if is_qualified:
                    location_stats[location]['qualified'] += 1
                else:
                    location_stats[location]['unqualified'] += 1

            # Update combined stats
            combined_stats[combined_key]['total'] += 1
            if is_qualified:
                combined_stats[combined_key]['qualified'] += 1
            else:
                combined_stats[combined_key]['unqualified'] += 1

            # Update corner classification stats
            corner_stats[corner_category]['total'] += 1
            if is_qualified:
                corner_stats[corner_category]['qualified'] += 1
            else:
                corner_stats[corner_category]['unqualified'] += 1

            # Update layer classification stats
            layer_stats[layer_category]['total'] += 1
            if is_qualified:
                layer_stats[layer_category]['qualified'] += 1
            else:
                layer_stats[layer_category]['unqualified'] += 1

            # Add to raw data with new columns
            raw_data.append({
                'robot_name': record.robot_name,
                'task_id': record.task_id,
                'process_name': record.process_name,
                'process_type': record.process_type,
                'connection_type': record.connection_type,
                'welding_position': position,
                'location': location,
                'rounding_type': corner_category,
                'welding_layer': layer_category,
                'corner_classification': corner_category,  # Keep for backward compatibility
                'layer_classification': layer_category,    # Keep for backward compatibility
                'procedure_description': record.seam_procedure_readable_string,
                'record_time': record.record_time.isoformat(),
                'eval_result': record.eval_result,
                'eval_result_type': record.eval_result_type,
                'is_qualified': is_qualified,
                'company_id': record.company_id
            })

        # Calculate qualification rates
        for stats_dict in [position_stats, location_stats, combined_stats, corner_stats, layer_stats]:
            for key, stats in stats_dict.items():
                if stats['total'] > 0:
                    stats['qualified_rate'] = round(
                        (stats['qualified'] / stats['total']) * 100,
                        2
                    )

        db.close()

        return jsonify({
            'success': True,
            'data': {
                'position_stats': dict(position_stats),
                'location_stats': dict(location_stats),
                'combined_stats': dict(combined_stats),
                'corner_stats': dict(corner_stats),
                'layer_stats': dict(layer_stats),
                'raw_data': raw_data,
                'summary': {
                    'total_records': len(results),
                    'date_range': {
                        'start': start_date_str,
                        'end': end_date_str
                    },
                    'company_ids': company_ids,
                    'device_ids': device_ids,
                    'device_type': device_type
                }
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# Register blueprint in main.py
# app.register_blueprint(query_data_bp)
