from flask import Flask, jsonify, request, Response
from flask_cors import CORS
from datetime import date, timedelta
import logging
import json
from analysis_service import DataAnalyzer
from welding_position_api import welding_position_bp
from welding_quality_by_category_api import welding_category_bp
from query_data_api import query_data_bp
from daily_trend_api import welding_trend_bp
from distance_analysis_api import distance_analysis_bp
from sync_api import sync_bp
from rail_query_api import rail_query_bp

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Register blueprints
app.register_blueprint(welding_position_bp)
app.register_blueprint(welding_category_bp)
app.register_blueprint(query_data_bp)
app.register_blueprint(welding_trend_bp)
app.register_blueprint(distance_analysis_bp)
app.register_blueprint(sync_bp)
app.register_blueprint(rail_query_bp)

data_analyzer = DataAnalyzer(db_path="welding_monitor.db")
logging.basicConfig(level=logging.INFO)


@app.route('/api/devices', methods=['GET'])
def get_devices():
    """Get all available devices"""
    try:
        devices = data_analyzer.get_all_devices()
        return jsonify(devices)
    except Exception as e:
        logging.error(f"Error fetching devices: {str(e)}")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/analysis/comprehensive', methods=['GET'])
def get_comprehensive_report():
    """Get comprehensive analysis including reliability, metrics, and correlations"""
    device_ids = request.args.getlist('device_ids')
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    run_type = request.args.get('run_type', type=int)  # NEW: Get run_type filter

    logging.info(f"Comprehensive API - Start: {start_date_str}, End: {end_date_str}, Devices: {device_ids}, RunType: {run_type}")

    try:
        start_date = date.fromisoformat(start_date_str) if start_date_str else date.today()
        end_date = date.fromisoformat(end_date_str) if end_date_str else date.today()

        # Get all analysis components with run_type filter
        reliability = data_analyzer.get_full_analysis(
            device_ids if device_ids else None,
            start_date,
            end_date,
            run_type
        )

        metrics = data_analyzer.get_welding_metrics(
            device_ids if device_ids else None,
            start_date,
            end_date,
            run_type
        )

        correlation = data_analyzer.get_correlation_analysis(
            device_ids if device_ids else None,
            start_date,
            end_date,
            run_type
        )

        position_analysis = data_analyzer.get_position_analysis(
            device_ids if device_ids else None,
            start_date,
            end_date,
            run_type
        )

        error_analysis = data_analyzer.get_error_analysis(
            device_ids if device_ids else None,
            start_date,
            end_date,
            run_type
        )

        device_task_counts = data_analyzer.get_device_task_counts(
            device_ids if device_ids else None,
            start_date,
            end_date,
            run_type
        )

        position_distance_analysis = data_analyzer.get_position_distance_analysis(
            device_ids if device_ids else None,
            start_date,
            end_date,
            run_type
        )

        daily_trends = data_analyzer.get_daily_trends(
            device_ids if device_ids else None,
            start_date,
            end_date,
            run_type
        )

        retry_coverage = data_analyzer.get_retry_coverage_analysis(
            device_ids if device_ids else None,
            start_date,
            end_date,
            run_type
        )

        return jsonify({
            "reliability": reliability,
            "metrics": metrics,
            "correlation_analysis": correlation,
            "position_analysis": position_analysis,
            "error_analysis": error_analysis,
            "device_task_counts": device_task_counts,
            "position_distance_analysis": position_distance_analysis,
            "daily_trends": daily_trends,
            "retry_coverage": retry_coverage
        })

    except Exception as e:
        logging.error(f"Error in comprehensive analysis: {str(e)}")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/analysis/reliability', methods=['GET'])
def get_reliability_report():
    """Get reliability analysis only"""
    device_ids = request.args.getlist('device_ids')
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    run_type = request.args.get('run_type', type=int)

    logging.info(f"Reliability API - Start: {start_date_str}, End: {end_date_str}, RunType: {run_type}")

    try:
        start_date = date.fromisoformat(start_date_str) if start_date_str else date(2025, 1, 1)
        end_date = date.fromisoformat(end_date_str) if end_date_str else date.today()

        results = data_analyzer.get_full_analysis(
            device_ids if device_ids else None,
            start_date,
            end_date,
            run_type
        )

        return jsonify(results)

    except Exception as e:
        logging.error(f"Error in reliability analysis: {str(e)}")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/analysis/trends', methods=['GET'])
def get_trends():
    """Get daily trends over the date range"""
    device_ids = request.args.getlist('device_ids')
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    run_type = request.args.get('run_type', type=int)

    try:
        start_date = date.fromisoformat(start_date_str) if start_date_str else date.today()
        end_date = date.fromisoformat(end_date_str) if end_date_str else date.today()

        trends = data_analyzer.get_daily_trends(
            device_ids if device_ids else None,
            start_date,
            end_date,
            run_type
        )

        return jsonify(trends)

    except Exception as e:
        logging.error(f"Error in trends analysis: {str(e)}")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/sync/status', methods=['GET'])
def get_sync_status():
    """Get current sync status"""
    try:
        return jsonify({
            "syncing": False,
            "message": "Ready to sync"
        })
    except Exception as e:
        logging.error(f"Error getting sync status: {str(e)}")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/sync/start', methods=['POST'])
def start_sync():
    """Start data synchronization from remote source using batch_sync()"""
    try:
        request_data = request.get_json() or {}
        device_ids = request_data.get('device_ids', [])
        start_date_str = request_data.get('start_date')
        end_date_str = request_data.get('end_date')

        start_date = date.fromisoformat(start_date_str) if start_date_str else date.today()
        end_date = date.fromisoformat(end_date_str) if end_date_str else date.today()

        logging.info(f"Starting batch sync for devices: {device_ids}, dates: {start_date} to {end_date}")

        def generate_sync_progress():
            """Generator function to stream sync progress"""
            import time

            try:
                try:
                    from sync_worker import batch_sync
                except ImportError:
                    logging.warning("batch_sync module not found, using simulation")
                    batch_sync = None

                total_days = (end_date - start_date).days + 1
                devices_to_sync = device_ids if device_ids else [d['device_id'] for d in
                                                                 data_analyzer.get_all_devices()]
                total_steps = len(devices_to_sync) * total_days
                current_step = 0

                yield f"data: {json.dumps({'progress': 0, 'message': f'Starting batch sync for {len(devices_to_sync)} devices over {total_days} days...', 'total': total_steps})}\n\n"
                time.sleep(0.5)

                if batch_sync is not None:
                    for device_id in devices_to_sync:
                        current_date = start_date

                        while current_date <= end_date:
                            current_step += 1
                            progress = int((current_step / total_steps) * 100)

                            message = f"Syncing {device_id} - {current_date.isoformat()}"
                            yield f"data: {json.dumps({'progress': progress, 'message': message, 'current': current_step, 'total': total_steps})}\n\n"

                            try:
                                batch_sync(device_id=device_id, sync_date=current_date)
                                logging.info(f"Successfully synced {device_id} for {current_date}")
                            except Exception as sync_error:
                                error_msg = f"Error syncing {device_id} on {current_date}: {str(sync_error)}"
                                logging.error(error_msg)
                                yield f"data: {json.dumps({'progress': progress, 'message': error_msg, 'error': True})}\n\n"

                            current_date += timedelta(days=1)
                            time.sleep(0.1)

                else:
                    for device_id in devices_to_sync:
                        current_date = start_date

                        while current_date <= end_date:
                            current_step += 1
                            progress = int((current_step / total_steps) * 100)

                            message = f"[SIMULATION] Syncing {device_id} - {current_date.isoformat()}"
                            yield f"data: {json.dumps({'progress': progress, 'message': message, 'current': current_step, 'total': total_steps})}\n\n"

                            time.sleep(0.1)
                            current_date += timedelta(days=1)

                yield f"data: {json.dumps({'progress': 100, 'message': f'Batch sync completed! Synced {len(devices_to_sync)} devices for {total_days} days.', 'completed': True})}\n\n"

            except Exception as e:
                error_message = f"Sync failed: {str(e)}"
                logging.error(error_message)
                yield f"data: {json.dumps({'progress': 0, 'message': error_message, 'error': True, 'completed': True})}\n\n"

        return Response(generate_sync_progress(), mimetype='text/event-stream')

    except Exception as e:
        logging.error(f"Error starting sync: {str(e)}")
        return jsonify({"success": False, "message": str(e)}), 500
@app.route('/api/analysis/error-hierarchy', methods=['GET'])
def get_error_hierarchy():
    """Get hierarchical error analysis grouped by position, device, procedure, error, and tip messages"""
    device_ids = request.args.getlist('device_ids')
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    run_type = request.args.get('run_type', type=int)

    logging.info(f"Error Hierarchy API - Start: {start_date_str}, End: {end_date_str}, RunType: {run_type}")

    try:
        start_date = date.fromisoformat(start_date_str) if start_date_str else date.today()
        end_date = date.fromisoformat(end_date_str) if end_date_str else date.today()

        results = data_analyzer.get_error_hierarchy(
            device_ids if device_ids else None,
            start_date,
            end_date,
            run_type
        )

        return jsonify(results)

    except Exception as e:
        logging.error(f"Error in error hierarchy analysis: {str(e)}")
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/api/welding-devices', methods=['GET'])
def get_welding_devices():
    """Get all available devices from welding_quality_combined table"""
    try:
        from database import SessionLocal
        from welding_combined_model import WeldingQualityCombined

        db = SessionLocal()
        devices = db.query(WeldingQualityCombined.robot_name).distinct().all()
        db.close()

        return jsonify([{"device_id": d[0]} for d in devices])
    except Exception as e:
        logging.error(f"Error fetching welding devices: {str(e)}")
        return jsonify({"success": False, "message": str(e)}), 500

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=8000, debug=True)