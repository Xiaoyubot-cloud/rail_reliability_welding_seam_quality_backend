from flask import Blueprint, jsonify, request
from datetime import datetime
from database import SessionLocal
from models import WeldingTask
from sqlalchemy import func
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

rail_query_bp = Blueprint('rail_query', __name__, url_prefix='/api/rail-query')

@rail_query_bp.route('/comprehensive', methods=['GET'])
def get_rail_reliability_data():
    """
    Get rail reliability welding data from welding_tasks table

    Query parameters:
    - start_date: YYYY-MM-DD
    - end_date: YYYY-MM-DD
    - device_ids: comma-separated strings (optional)
    - run_type: integer (optional)
    """
    try:
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        device_ids_str = request.args.get('device_ids', '')
        run_type = request.args.get('run_type', '')

        if not all([start_date_str, end_date_str]):
            return jsonify({
                'success': False,
                'error': 'Missing required parameters: start_date, end_date'
            }), 400

        # Parse dates
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()

        # Parse device IDs
        device_ids = [d.strip() for d in device_ids_str.split(',') if d.strip()]

        # Build query
        db = SessionLocal()
        query = db.query(WeldingTask).filter(
            WeldingTask.welding_date >= start_date,
            WeldingTask.welding_date <= end_date
        )

        # Add device filter if specified
        if device_ids:
            query = query.filter(WeldingTask.device_id.in_(device_ids))

        # Add run_type filter if specified
        if run_type:
            try:
                run_type_int = int(run_type)
                query = query.filter(WeldingTask.run_type == run_type_int)
            except ValueError:
                logger.warning(f"Invalid run_type: {run_type}, ignoring filter")

        # Execute query
        records = query.all()
        total_records = len(records)

        logger.info(f"Found {total_records} rail reliability records")

        # Transform to response format
        data = []
        for record in records:
            data.append({
                'id': record.id,
                'welding_id': record.welding_id,
                'device_id': record.device_id,
                'device_type': record.device_type,
                'welding_date': record.welding_date.isoformat() if record.welding_date else None,
                'run_type': record.run_type,
                'seam_length': record.seam_length,
                'welding_position': record.welding_position,
                'procedure_name': record.procedure_name,
                'task_welding_result': record.task_welding_result,
                'error_class': record.error_class,
                'retry_count': record.retry_count,
                'start_point_distance': record.start_point_distance,
                'end_point_distance': record.end_point_distance,
                'robot_position': getattr(record, 'robot_position', None),
                'process_name': getattr(record, 'process_name', None)
            })

        # Calculate statistics
        device_stats = {}
        error_stats = {}
        position_stats = {}

        for record in records:
            # Device statistics
            device = record.device_id
            if device not in device_stats:
                device_stats[device] = {'total': 0, 'failed': 0, 'success_rate': 0}
            device_stats[device]['total'] += 1
            if record.task_welding_result and 'fail' in str(record.task_welding_result).lower():
                device_stats[device]['failed'] += 1

            # Error class statistics
            error = record.error_class or 'No Error'
            error_stats[error] = error_stats.get(error, 0) + 1

            # Position statistics
            position = record.welding_position or 'Unknown'
            position_stats[position] = position_stats.get(position, 0) + 1

        # Calculate success rates
        for device in device_stats:
            total = device_stats[device]['total']
            failed = device_stats[device]['failed']
            success_rate = ((total - failed) / total * 100) if total > 0 else 0
            device_stats[device]['success_rate'] = round(success_rate, 2)

        db.close()

        return jsonify({
            'success': True,
            'data': {
                'records': data,
        'total_records': total_records,
                'statistics': {
                    'by_device': device_stats,
            'by_error': error_stats,
            'by_position': position_stats
                }
        },
            'summary': {
        'date_range': f"{start_date_str} to {end_date_str}",
                'total_devices': len(device_stats)
    }
        })

    except Exception as e:
        logger.error(f"Error fetching rail reliability data: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
