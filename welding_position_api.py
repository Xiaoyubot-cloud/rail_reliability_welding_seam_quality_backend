from flask import Blueprint, jsonify, request
from datetime import datetime
from database import SessionLocal
from welding_combined_model import WeldingQualityCombined
from sqlalchemy import text
from collections import defaultdict

welding_position_bp = Blueprint('welding_position', __name__, url_prefix='/api/welding-position')

@welding_position_bp.route('/quality-stats', methods=['GET'])
def get_welding_position_quality_stats():
    """
    Get welding position quality statistics

    Query parameters:
    - start_date: YYYY-MM-DD
    - end_date: YYYY-MM-DD
    - company_id: int
    - device_ids: comma-separated string (optional)
    - device_type: string (optional) - filter by device type: 'ur7e' or 'ur12e'
    """
    try:
        # Parse query parameters
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        company_id = request.args.get('company_id', type=int)
        device_ids_str = request.args.get('device_ids', '')
        device_type = request.args.get('device_type', '')

        if not all([start_date_str, end_date_str, company_id]):
            return jsonify({
                'success': False,
                'error': 'Missing required parameters: start_date, end_date, company_id'
            }), 400

        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        end_date = end_date.replace(hour=23, minute=59, second=59)

        device_ids = []
        if device_ids_str:
            device_ids = [d.strip() for d in device_ids_str.split(',') if d.strip()]

        db = SessionLocal()

        # Build base query using combined table
        query = db.query(WeldingQualityCombined).filter(
            WeldingQualityCombined.company_id == company_id,
            WeldingQualityCombined.record_time >= start_date,
            WeldingQualityCombined.record_time <= end_date
        )

        # Filter out records with missing welding_position (critical for position analysis)
        query = query.filter(WeldingQualityCombined.welding_position.isnot(None))

        # Filter by device IDs if provided (takes precedence over device_type)
        if device_ids:
            query = query.filter(WeldingQualityCombined.robot_name.in_(device_ids))
        # Filter by device type if provided
        elif device_type and device_type in ['ur7e', 'ur12e']:
            # Convert to uppercase to match stored values (UR7e, UR12e)
            query = query.filter(WeldingQualityCombined.device_type == device_type.upper())

        results = query.all()

        # Process results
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

        for record in results:
            # Directly use the new columns
            position = record.welding_position or '未知'
            location = record.device_type  # device_type stores UR7e/UR12e
            combined_key = f"{position}_{location}" if location else position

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

        # Calculate rates
        for stats_dict in [position_stats, location_stats, combined_stats]:
            for key, stats in stats_dict.items():
                if stats['total'] > 0:
                    stats['qualified_rate'] = round(
                        (stats['qualified'] / stats['total']) * 100, 2
                    )

        db.close()

        return jsonify({
            'success': True,
            'data': {
                'position_stats': dict(position_stats),
                'location_stats': dict(location_stats),
                'combined_stats': dict(combined_stats),
                'summary': {
                    'total_records': len(results),
                    'date_range': {
                        'start': start_date_str,
                        'end': end_date_str
                    },
                    'company_id': company_id,
                    'device_ids': device_ids
                }
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@welding_position_bp.route('/raw-data', methods=['GET'])
def get_welding_position_raw_data():
    """
    Get raw welding position data with evaluation results

    Query parameters:
    - start_date: YYYY-MM-DD
    - end_date: YYYY-MM-DD
    - company_id: int
    - device_ids: comma-separated string (optional)
    - device_type: string (optional) - filter by device type: 'ur7e' or 'ur12e'
    - position_filter: string (optional) - filter by welding position
    """
    try:
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        company_id = request.args.get('company_id', type=int)
        device_ids_str = request.args.get('device_ids', '')
        device_type = request.args.get('device_type', '')
        position_filter = request.args.get('position_filter', '')

        if not all([start_date_str, end_date_str, company_id]):
            return jsonify({
                'success': False,
                'error': 'Missing required parameters'
            }), 400

        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        end_date = end_date.replace(hour=23, minute=59, second=59)

        device_ids = []
        if device_ids_str:
            device_ids = [d.strip() for d in device_ids_str.split(',') if d.strip()]

        db = SessionLocal()

        query = db.query(WeldingQualityCombined).filter(
            WeldingQualityCombined.company_id == company_id,
            WeldingQualityCombined.record_time >= start_date,
            WeldingQualityCombined.record_time <= end_date
        )

        # Filter by device type if provided
        if device_type and device_type in ['ur7e', 'ur12e']:
            # Convert to uppercase to match stored values (UR7e, UR12e)
            query = query.filter(WeldingQualityCombined.device_type == device_type.upper())
        # Filter by device IDs if provided (takes precedence over device_type)
        elif device_ids:
            query = query.filter(WeldingQualityCombined.robot_name.in_(device_ids))

        results = query.all()

        raw_data = []
        for record in results:
            # Directly use the new columns
            position = record.welding_position or '未知'

            if position_filter and position != position_filter:
                continue

            raw_data.append({
                'robot_name': record.robot_name,
                'task_id': record.task_id,
                'welding_position': position,
                'location': record.device_type,  # device_type stores UR7e/UR12e
                'procedure_description': record.seam_procedure_readable_string,
                'record_time': record.record_time.isoformat(),
                'eval_result': record.eval_result,
                'eval_result_type': record.eval_result_type,
                'is_qualified': record.eval_result == 1
            })

        db.close()

        return jsonify({
            'success': True,
            'data': {
                'records': raw_data,
                'total_count': len(raw_data)
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# Register blueprint in main.py
# app.register_blueprint(welding_position_bp)
