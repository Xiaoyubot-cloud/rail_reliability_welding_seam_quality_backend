from flask import Blueprint, jsonify, request
from datetime import datetime, timedelta
from database import SessionLocal
from welding_combined_model import WeldingQualityCombined
from sqlalchemy import text, func

welding_trend_bp = Blueprint('welding_trend', __name__, url_prefix='/api/welding-trend')

@welding_trend_bp.route('/daily-qualification-rates', methods=['GET'])
def get_daily_qualification_rates():
    """
    Get daily qualification rates for a date range

    Query parameters:
    - start_date: YYYY-MM-DD
    - end_date: YYYY-MM-DD
    - company_ids: comma-separated integers (optional, default: 2)
    - device_ids: comma-separated strings (optional)
    - device_type: string (optional) - 'ur7e' or 'ur12e'
    """
    try:
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        company_ids_str = request.args.get('company_ids', '')
        device_ids_str = request.args.get('device_ids', '')
        device_type = request.args.get('device_type', '')

        if not all([start_date_str, end_date_str]):
            return jsonify({
                'success': False,
                'error': 'Missing required parameters: start_date, end_date'
            }), 400

        # Parse dates
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        end_date = end_date.replace(hour=23, minute=59, second=59)

        # Parse company IDs - if empty, default to [2]
        if company_ids_str:
            company_ids = [int(c.strip()) for c in company_ids_str.split(',') if c.strip()]
        else:
            company_ids = [2]

        # Parse device IDs
        device_ids = [d.strip() for d in device_ids_str.split(',') if d.strip()]

        db = SessionLocal()

        # Build base query - get all records for the date range and calculate in Python
        # This avoids SQLAlchemy compatibility issues with different database backends
        query = db.query(
            WeldingQualityCombined
        ).filter(
            WeldingQualityCombined.company_id.in_(company_ids),
            WeldingQualityCombined.record_time >= start_date,
            WeldingQualityCombined.record_time <= end_date,
            WeldingQualityCombined.welding_position.isnot(None)
        )

        # Add device filter if provided
        if device_ids:
            query = query.filter(WeldingQualityCombined.robot_name.in_(device_ids))
        elif device_type and device_type in ['ur7e', 'ur12e']:
            query = query.filter(WeldingQualityCombined.device_type == device_type.upper())

        # Get all results
        all_records = query.all()

        db.close()

        # Process data in Python to calculate daily rates
        from collections import defaultdict
        daily_stats = defaultdict(lambda: {'qualified': 0, 'total': 0})

        for record in all_records:
            date_key = record.record_time.date().isoformat()
            daily_stats[date_key]['total'] += 1
            if record.eval_result == 1:
                daily_stats[date_key]['qualified'] += 1

        # Sort by date and prepare chart data
        chart_data = []
        for date_key in sorted(daily_stats.keys()):
            stats = daily_stats[date_key]
            qualified_rate = round((stats['qualified'] / stats['total']) * 100, 2) if stats['total'] > 0 else 0

            chart_data.append({
                'date': date_key,
                'qualified': stats['qualified'],
                'total': stats['total'],
                'qualified_rate': qualified_rate
            })

        return jsonify({
            'success': True,
            'data': {
                'chart_data': chart_data,
                'summary': {
                    'start_date': start_date_str,
                    'end_date': end_date_str,
                    'company_ids': company_ids,
                    'device_ids': device_ids,
                    'device_type': device_type,
                    'total_days': len(chart_data)
                }
            }
        })

    except Exception as e:
        import traceback
        error_msg = f"Error: {str(e)}\n{traceback.format_exc()}"
        print(error_msg)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@welding_trend_bp.route('/daily-tasks', methods=['GET'])
def get_daily_tasks():
    """
    Get detailed tasks for a specific date

    Query parameters:
    - date: YYYY-MM-DD
    - company_ids: comma-separated integers (optional, default: 2)
    - device_ids: comma-separated strings (optional)
    - device_type: string (optional) - 'ur7e' or 'ur12e'
    """
    try:
        date_str = request.args.get('date')
        company_ids_str = request.args.get('company_ids', '')
        device_ids_str = request.args.get('device_ids', '')
        device_type = request.args.get('device_type', '')

        if not date_str:
            return jsonify({
                'success': False,
                'error': 'Missing required parameter: date'
            }), 400

        # Parse date
        target_date = datetime.strptime(date_str, '%Y-%m-%d')
        next_date = target_date + timedelta(days=1)

        # Parse company IDs - if empty, default to [2]
        if company_ids_str:
            company_ids = [int(c.strip()) for c in company_ids_str.split(',') if c.strip()]
        else:
            company_ids = [2]

        # Parse device IDs
        device_ids = [d.strip() for d in device_ids_str.split(',') if d.strip()]

        db = SessionLocal()

        # Build query for detailed tasks
        query = db.query(
            WeldingQualityCombined.task_id,
            WeldingQualityCombined.robot_name.label('device_id'),
            WeldingQualityCombined.eval_result,
            WeldingQualityCombined.eval_result_type.label('result'),
            WeldingQualityCombined.welding_position,
            WeldingQualityCombined.device_type
        ).filter(
            WeldingQualityCombined.company_id.in_(company_ids),
            WeldingQualityCombined.record_time >= target_date,
            WeldingQualityCombined.record_time < next_date,
            WeldingQualityCombined.welding_position.isnot(None)
        )

        # Add device filter if provided
        if device_ids:
            query = query.filter(WeldingQualityCombined.robot_name.in_(device_ids))
        elif device_type and device_type in ['ur7e', 'ur12e']:
            query = query.filter(WeldingQualityCombined.device_type == device_type.upper())

        # Get all records
        records = query.all()

        db.close()

        # Format tasks data
        tasks = []
        for record in records:
            # Map eval_result to succeed/failed
            result = 'succeed' if record.eval_result == 1 else 'failed'

            tasks.append({
                'welding_id': f"{record.task_id}",
                'device_id': record.device_id,
                'result': result,
                'distance': None,  # Placeholder, would need actual distance column
                'date': date_str,
                'position': record.welding_position,
                'device_type': record.device_type
            })

        return jsonify({
            'success': True,
            'data': {
                'date': date_str,
                'tasks': tasks,
                'total': len(tasks)
            }
        })

    except Exception as e:
        import traceback
        error_msg = f"Error: {str(e)}\n{traceback.format_exc()}"
        print(error_msg)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# Register blueprint in main.py
# app.register_blueprint(welding_trend_bp)
