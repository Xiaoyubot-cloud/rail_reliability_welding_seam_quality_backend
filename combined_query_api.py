from flask import Blueprint, jsonify, request
from datetime import datetime
from database import SessionLocal
from sqlalchemy import text
from collections import defaultdict

query_combined_bp = Blueprint('query_combined', __name__, url_prefix='/api/query-combined')

# Use existing database connection to query the combined table

@query_combined_bp.route('/comprehensive', methods=['GET'])
def get_comprehensive_combined():
    """
    Get comprehensive welding data from combined table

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
        device_type = request.args.get('device_type', '')

        db = SessionLocal()

        # Build query based on the combined table structure
        query_parts = [
            "SELECT * FROM welding_quality_combined",
            "WHERE company_id IN :company_ids",
            "AND record_time >= :start_date",
            "AND record_time <= :end_date"
        ]

        params = {
            'company_ids': tuple(company_ids),
            'start_date': start_date,
            'end_date': end_date
        }

        # Add device_type filter if provided
        if device_type and device_type in ['ur7e', 'ur12e']:
            query_parts.append("AND device_type = :device_type")
            params['device_type'] = device_type.upper()  # Convert to uppercase
        # Add device filter if provided (takes precedence over device_type)
        elif device_ids:
            query_parts.append("AND robot_name IN :device_ids")
            params['device_ids'] = tuple(device_ids)

        # Build final query
        query = " ".join(query_parts)
        result = db.execute(text(query), params)
        records = result.fetchall()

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

        device_stats = defaultdict(lambda: {
            'total': 0,
            'qualified': 0,
            'unqualified': 0,
            'qualified_rate': 0.0
        })

        raw_data = []

        # Process records
        for record in records:
            # eval_result: 1 = qualified, 2 = unqualified
            is_qualified = record.eval_result == 1

            # Update position stats
            position_stats['all']['total'] += 1
            if is_qualified:
                position_stats['all']['qualified'] += 1
            else:
                position_stats['all']['unqualified'] += 1

            # Update device stats
            device_stats[record.robot_name]['total'] += 1
            if is_qualified:
                device_stats[record.robot_name]['qualified'] += 1
            else:
                device_stats[record.robot_name]['unqualified'] += 1

            # Add to raw data with new columns
            raw_data.append({
                'robot_name': record.robot_name,
                'task_id': record.task_id,
                'device_type': record.device_type,
                'process_name': record.process_name,
                'process_type': record.process_type,
                'connection_type': record.connection_type,
                'welding_position': record.welding_position,
                'rounding_type': record.rounding_type,
                'welding_layer': record.welding_layer,
                'seam_procedure_readable_string': record.seam_procedure_readable_string,
                'company_id': record.company_id,
                'record_time': record.record_time.isoformat(),
                'eval_result': record.eval_result,
                'eval_result_type': record.eval_result_type,
                'is_qualified': is_qualified
            })

        # Calculate qualification rates
        for stats_dict in [position_stats, location_stats, device_stats]:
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
                'device_stats': dict(device_stats),
                'raw_data': raw_data,
                'summary': {
                    'total_records': len(records),
                    'date_range': {
                        'start': start_date_str,
                        'end': end_date_str
                    },
                    'company_ids': company_ids,
                    'device_ids': device_ids
                }
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
