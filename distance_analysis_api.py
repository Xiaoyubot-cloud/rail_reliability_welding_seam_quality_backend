from flask import Blueprint, jsonify, request
from datetime import datetime, timedelta
from database import SessionLocal
from welding_combined_model import WeldingQualityCombined
from models import WeldingTask
from sqlalchemy import text, func, and_
from collections import defaultdict
import logging
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

distance_analysis_bp = Blueprint('distance_analysis', __name__, url_prefix='/api/distance-analysis')

@distance_analysis_bp.route('/seam-distance-stats', methods=['GET'])
def get_seam_distance_stats():
    """
    Get welding seam distance statistics grouped by 5cm bins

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

        # Parse company IDs (default to all companies 0-20 if not specified)
        if company_ids_str:
            company_ids = [int(c.strip()) for c in company_ids_str.split(',') if c.strip()]
        else:
            company_ids = list(range(21))  # 0-20 inclusive

        # Parse device IDs
        device_ids = [d.strip() for d in device_ids_str.split(',') if d.strip()]

        db = SessionLocal()

        # Get all welding records in date range
        query = db.query(
            WeldingQualityCombined.task_id,
            WeldingQualityCombined.robot_name.label('device_id'),
            WeldingQualityCombined.welding_position,
            WeldingQualityCombined.device_type,
            WeldingQualityCombined.eval_result,
            WeldingQualityCombined.record_time
        ).filter(
            WeldingQualityCombined.company_id.in_(company_ids),
            WeldingQualityCombined.record_time >= start_date,
            WeldingQualityCombined.record_time <= end_date,
            WeldingQualityCombined.welding_position.isnot(None)
        )

        # Add device filters
        if device_ids:
            query = query.filter(WeldingQualityCombined.robot_name.in_(device_ids))
        elif device_type and device_type in ['ur7e', 'ur12e']:
            query = query.filter(WeldingQualityCombined.device_type == device_type.upper())

        welding_records = query.all()

        # Initialize data structures - we'll populate charts_data dynamically
        charts_data = {}
        missing_in_tasks = []
        missing_distance = []
        distance_bins = defaultdict(lambda: defaultdict(lambda: {
            'qualified': 0,
            'total': 0,
            'welding_ids': []
        }))
        qualification_lookup = {}
        processed_count = 0

        logger.info(f"Found {len(welding_records)} welding records for distance analysis")

        # Process each welding record
        for record in welding_records:
            # Get max distance from welding_tasks table
            try:
                task_record = db.query(WeldingTask).filter(
                    WeldingTask.welding_id == record.task_id
                ).first()

                if not task_record:
                    missing_in_tasks.append({
                        'task_id': record.task_id,
                        'device': record.device_id,
                        'date': record.record_time.isoformat(),
                        'position': record.welding_position
                    })
                    continue

                # Calculate max distance in millimeters
                start_dist = getattr(task_record, 'start_point_distance', None)
                end_dist = getattr(task_record, 'end_point_distance', None)

                if start_dist is None or end_dist is None:
                    missing_distance.append({
                        'welding_id': record.task_id,
                        'device': record.device_id,
                        'date': record.record_time.isoformat(),
                        'position': normalized_position,
                        'start_distance_m': start_dist,
                        'end_distance_m': end_dist
                    })
                    continue

                # Convert from meters to millimeters
                max_distance_m = max(float(start_dist), float(end_dist))
                max_distance_mm = max_distance_m * 1000  # Convert m to mm

                # Bin by 50mm bins
                bin_size = 50  # mm
                distance_bin = (int(max_distance_mm / bin_size) * bin_size)

                # Determine key for charts using actual position from database (with corruption)
                chart_key = f"{record.device_type}_{record.welding_position}"

                # Ensure the chart key exists in charts_data
                if chart_key not in charts_data:
                    charts_data[chart_key] = []

                if task_record:
                    distance_bins[chart_key][distance_bin]['total'] += 1
                    distance_bins[chart_key][distance_bin]['welding_ids'].append(record.task_id)

                    # Store qualification info - handle errors accessing eval_result_type and include error_message
                    try:
                        eval_result_type = record.eval_result_type or ''
                    except:
                        eval_result_type = ''

                    try:
                        error_message = record.error_message or ''
                    except:
                        error_message = ''

                    qualification_lookup[record.task_id] = {
                        'eval_result': record.eval_result,
                        'eval_result_type': eval_result_type,
                        'error_message': error_message,
                        'is_qualified': record.eval_result == 1
                    }

                    # Count as qualified if eval_result=1
                    if record.eval_result == 1:
                        distance_bins[chart_key][distance_bin]['qualified'] += 1

                    processed_count += 1  # Increment counter for successful processing

            except Exception as e:
                logging.error(f"Error processing task {record.task_id}: {str(e)}")
                continue

        # Prepare chart data for each group
        debug_summary = {}
        for chart_key in charts_data.keys():
            chart_data = []
            debug_summary[chart_key] = {}

            for distance_bin, stats in sorted(distance_bins[chart_key].items()):
                qualified_rate = round(
                    (stats['qualified'] / stats['total']) * 100, 2
                ) if stats['total'] > 0 else 0

                # Debug logging
                debug_summary[chart_key][distance_bin] = {
                    'total': stats['total'],
                    'qualified': stats['qualified'],
                    'rate': qualified_rate,
                    'welding_ids_count': len(stats['welding_ids'])
                }

                chart_data.append({
                    'distance': f"{distance_bin}-{distance_bin + 50}mm",
                    'distance_value': distance_bin,
                    'qualified_rate': qualified_rate,
                    'total': stats['total'],
                    'qualified': stats['qualified'],
                    'welding_ids': stats['welding_ids']
                })

            charts_data[chart_key] = chart_data

        logging.info(f"Distance analysis debug: {json.dumps(debug_summary, indent=2)}")

        db.close()

        return jsonify({
            'success': True,
            'data': {
                'charts': charts_data,
                'missing_data': {
                    'not_in_tasks_table': missing_in_tasks,
                    'no_distance_data': missing_distance
                },
                'summary': {
                    'total_records': len(welding_records),
                    'records_with_distance': sum(len(chart) for chart in charts_data.values()),
                    'missing_in_tasks': len(missing_in_tasks),
                    'missing_distance_data': len(missing_distance),
                    'available_distance_records': processed_count
                },
                'qualification_lookup': qualification_lookup
            }
        })

    except Exception as e:
        import traceback
        error_msg = f"Error: {str(e)}\n{traceback.format_exc()}"
        logging.error(error_msg)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@distance_analysis_bp.route('/check-missing-ids', methods=['GET'])
def check_missing_ids():
    """Check for welding_ids missing in welding_tasks table"""
    try:
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        company_ids_str = request.args.get('company_ids', '')

        if not all([start_date_str, end_date_str]):
            return jsonify({
                'success': False,
                'error': 'Missing required parameters: start_date, end_date'
            }), 400

        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        end_date = end_date.replace(hour=23, minute=59, second=59)

        if company_ids_str:
            company_ids = [int(c.strip()) for c in company_ids_str.split(',') if c.strip()]
        else:
            company_ids = [2]

        db = SessionLocal()

        # Get all task_ids from combined table
        combined_query = db.query(WeldingQualityCombined.task_id).filter(
            WeldingQualityCombined.company_id.in_(company_ids),
            WeldingQualityCombined.record_time >= start_date,
            WeldingQualityCombined.record_time <= end_date
        ).distinct()

        combined_ids = {row.task_id for row in combined_query.all()}

        # Get all welding_ids from welding_tasks table
        tasks_query = db.query(WeldingTask.welding_id).distinct()
        tasks_ids = {row.welding_id for row in tasks_query.all()}

        # Find missing IDs
        missing_ids = []
        for welding_id in combined_ids - tasks_ids:
            record = db.query(WeldingQualityCombined).filter(
                WeldingQualityCombined.task_id == welding_id
            ).first()

            if record:
                missing_ids.append({
                    'welding_id': welding_id,
                    'device': record.robot_name,
                    'date': record.record_time.isoformat(),
                    'position': record.welding_position
                })

        db.close()

        return jsonify({
            'success': True,
            'data': {
                'missing_welding_ids': missing_ids,
                'count': len(missing_ids)
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# Register blueprint in main.py
# app.register_blueprint(distance_analysis_bp)
