from flask import Blueprint, jsonify, request
from datetime import datetime
from database import SessionLocal
from welding_combined_model import WeldingQualityCombined
from sqlalchemy import text
from collections import defaultdict

welding_category_bp = Blueprint('welding_category', __name__, url_prefix='/api/welding-category')

@welding_category_bp.route('/qualification-rates', methods=['GET'])
def get_qualification_rates_by_category():
    """
    Get qualification rates by corner and layer categories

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
        company_ids_str = request.args.get('company_ids', '2')
        device_ids_str = request.args.get('device_ids', '')
        device_type = request.args.get('device_type', '')

        if not all([start_date_str, end_date_str]):
            return jsonify({
                'success': False,
                'error': 'Missing required parameters: start_date, end_date'
            }), 400

        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        end_date = end_date.replace(hour=23, minute=59, second=59)

        company_ids = [int(c.strip()) for c in company_ids_str.split(',') if c.strip()]
        device_ids = [d.strip() for d in device_ids_str.split(',') if d.strip()]

        db = SessionLocal()

        # Build base query using combined table
        query = db.query(WeldingQualityCombined).filter(
            WeldingQualityCombined.company_id.in_(company_ids),
            WeldingQualityCombined.record_time >= start_date,
            WeldingQualityCombined.record_time <= end_date,
            WeldingQualityCombined.eval_result.in_([1, 2]),  # Only qualified and unqualified
        )

        # Filter by device IDs if provided (takes precedence over device_type)
        if device_ids:
            query = query.filter(WeldingQualityCombined.robot_name.in_(device_ids))
        # Filter by device type if provided
        elif device_type and device_type in ['ur7e', 'ur12e']:
            # Convert to uppercase to match stored values (UR7e, UR12e)
            query = query.filter(WeldingQualityCombined.device_type == device_type.upper())

        results = query.all()

        # Initialize statistics structure
        positions = ['立焊_UR7e', '立焊_UR12e', '横焊_UR7e', '横焊_UR12e']
        categories = ['前包角', '后包角', '前后包角', '无包角', '单层单道', '多层多道']

        stats = {}
        for position in positions:
            stats[position] = {}
            for category in categories:
                stats[position][category] = {
                    'total': 0,
                    'qualified': 0,
                    'unqualified': 0,
                    'qualified_rate': 0.0
                }

        # Process results
        for record in results:
            # Use the new columns directly
            position = record.welding_position
            if not position or position not in positions:
                continue

            # Extract categories from new columns
            corner_category = record.rounding_type or '未知'
            layer_category = record.welding_layer or '未知'

            # Update statistics for corner categories
            if corner_category in categories:
                stats[position][corner_category]['total'] += 1
                if record.eval_result == 1:  # qualified
                    stats[position][corner_category]['qualified'] += 1
                else:
                    stats[position][corner_category]['unqualified'] += 1

            # Update statistics for layer categories
            if layer_category in categories:
                stats[position][layer_category]['total'] += 1
                if record.eval_result == 1:  # qualified
                    stats[position][layer_category]['qualified'] += 1
                else:
                    stats[position][layer_category]['unqualified'] += 1

        db.close()

        # Calculate qualification rates
        for position in positions:
            for category in categories:
                if stats[position][category]['total'] > 0:
                    stats[position][category]['qualified_rate'] = round(
                        (stats[position][category]['qualified'] / stats[position][category]['total']) * 100,
                        2
                    )

        return jsonify({
            'success': True,
            'data': {
                'stats': stats,
                'date_range': {
                    'start': start_date_str,
                    'end': end_date_str
                },
                'company_ids': company_ids,
                'device_ids': device_ids,
                'device_type': device_type
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# Register blueprint in main.py
# app.register_blueprint(welding_category_bp)
