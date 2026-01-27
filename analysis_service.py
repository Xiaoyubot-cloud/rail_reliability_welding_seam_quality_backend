import sqlite3
import json
import logging
from datetime import date, timedelta
from typing import List, Dict, Any, Optional
from collections import defaultdict


class DataAnalyzer:
    def __init__(self, db_path: str = "welding_monitor.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row

    def _is_valid_task(self, row: sqlite3.Row) -> bool:
        """Check if a task is valid (not aborted due to device failure)"""
        result_messages = row['result_message_records']
        if not result_messages:
            return True

        try:
            if isinstance(result_messages, str):
                messages = json.loads(result_messages)
            else:
                messages = result_messages

            if isinstance(messages, list) and len(messages) > 0:
                last_message = messages[-1]
                if last_message == "设备故障，任务中止":
                    return False

        except (json.JSONDecodeError, TypeError, KeyError):
            pass

        return True

    def _filter_valid_tasks(self, rows: List[sqlite3.Row]) -> List[sqlite3.Row]:
        """Filter out invalid tasks from a list of rows"""
        return [row for row in rows if self._is_valid_task(row)]

    def get_all_devices(self) -> List[Dict[str, str]]:
        """Get all unique device IDs from the database"""
        query = "SELECT DISTINCT device_id FROM welding_tasks ORDER BY device_id"
        cur = self.conn.execute(query)
        rows = cur.fetchall()
        return [{"device_id": row['device_id']} for row in rows]

    def get_full_analysis(self, device_ids: Optional[List[str]], start_date: date, end_date: date, run_type: Optional[int] = None):
        """Return retry statistics (1-5 attempts) grouped by device"""
        query = """
                SELECT device_id, retry_count, task_welding_result, result_message_records, run_type
                FROM welding_tasks
                WHERE welding_date >= ?
                  AND welding_date <= ?
                """
        params = [start_date.isoformat(), end_date.isoformat()]

        if device_ids:
            placeholders = ','.join(['?'] * len(device_ids))
            query += f" AND device_id IN ({placeholders})"
            params.extend(device_ids)

        if run_type is not None:
            query += " AND run_type = ?"
            params.append(run_type)

        cur = self.conn.execute(query, params)
        rows = cur.fetchall()

        rows = self._filter_valid_tasks(rows)

        if not rows:
            return {"overall": {}, "device_comparison": {}}

        overall_stats = self.calculate_retry_stats(rows)

        device_comparison = {}
        unique_devices = set(row['device_id'] for row in rows)
        for d_id in unique_devices:
            device_rows = [r for r in rows if r['device_id'] == d_id]
            device_comparison[d_id] = self.calculate_retry_stats(device_rows)

        return {
            "overall": overall_stats,
            "device_comparison": device_comparison
        }

    def calculate_retry_stats(self, rows: List[sqlite3.Row]) -> Dict[str, float]:
        """Calculate success rate for each retry tier"""
        print("Calculate success rate for each retry tier")
        stats = {}
        for i in range(1, 6):
            tier_rows = [r for r in rows if int(r['retry_count']) == i]
            total = len(tier_rows)
            succeed = sum(1 for r in tier_rows if r['task_welding_result'] == 'succeed')
            rate = round((succeed / total * 100), 2) if total > 0 else 0
            stats[f"{i}次停靠成功率"] = rate
        return stats

    def get_device_task_counts(self, device_ids: Optional[List[str]], start_date: date, end_date: date, run_type: Optional[int] = None):
        """Get detailed task counts for each device and retry tier"""
        query = """
                SELECT device_id, retry_count, task_welding_result, result_message_records, run_type
                FROM welding_tasks
                WHERE welding_date >= ?
                  AND welding_date <= ?
                """
        params = [start_date.isoformat(), end_date.isoformat()]

        if device_ids:
            placeholders = ','.join(['?'] * len(device_ids))
            query += f" AND device_id IN ({placeholders})"
            params.extend(device_ids)

        if run_type is not None:
            query += " AND run_type = ?"
            params.append(run_type)

        cur = self.conn.execute(query, params)
        rows = cur.fetchall()

        rows = self._filter_valid_tasks(rows)

        device_counts = defaultdict(lambda: defaultdict(lambda: {"total": 0, "success": 0}))

        for row in rows:
            device = row['device_id']
            retry = int(row['retry_count'])
            key = f"{retry}次停靠成功率"

            device_counts[device][key]["total"] += 1
            if row['task_welding_result'] == 'succeed':
                device_counts[device][key]["success"] += 1

        return dict(device_counts)

    def get_welding_metrics(self, device_ids: Optional[List[str]], start_date: date, end_date: date, run_type: Optional[int] = None):
        """Extended physical metrics: seam length, error distributions, and positions"""
        query = """
                SELECT *
                FROM welding_tasks
                WHERE welding_date >= ?
                  AND welding_date <= ?
                """
        params = [start_date.isoformat(), end_date.isoformat()]

        if device_ids:
            placeholders = ','.join(['?'] * len(device_ids))
            query += f" AND device_id IN ({placeholders})"
            params.extend(device_ids)

        if run_type is not None:
            query += " AND run_type = ?"
            params.append(run_type)

        cur = self.conn.execute(query, params)
        rows = cur.fetchall()

        rows = self._filter_valid_tasks(rows)

        total_count = len(rows)
        if total_count == 0:
            return {
                "summary": {"total_tasks": 0, "success_rate": "0%", "failure_count": 0, "avg_retry_count": 0},
                "physical_metrics": {},
                "distributions": {}
            }

        success_count = 0
        seam_lengths = []
        robot_distances = []
        total_retry_count = 0
        error_distribution = {}
        procedure_usage = {}
        pos_counts = {"立焊": 0, "横焊": 0, "其他": 0}

        def parse_list(data):
            if not data:
                return []
            if isinstance(data, str):
                try:
                    return json.loads(data)
                except:
                    return [data]
            return data

        for row in rows:
            if row['task_welding_result'] == 'succeed':
                success_count += 1
            total_retry_count += (row['retry_count'] or 0)

            if row['seam_length'] is not None:
                seam_lengths.append(row['seam_length'])
            if row['start_point_distance'] is not None:
                robot_distances.append(row['start_point_distance'])

            for err in parse_list(row['error_class']):
                error_distribution[err] = error_distribution.get(err, 0) + 1
            for proc in parse_list(row['procedure_name']):
                procedure_usage[proc] = procedure_usage.get(proc, 0) + 1

            pos = row['welding_position']
            if pos in pos_counts:
                pos_counts[pos] += 1
            else:
                pos_counts["其他"] += 1

        avg_seam = sum(seam_lengths) / len(seam_lengths) if seam_lengths else 0
        avg_dist = sum(robot_distances) / len(robot_distances) if robot_distances else 0

        return {
            "summary": {
                "total_tasks": total_count,
                "success_rate": f"{(success_count / total_count * 100):.2f}%",
                "failure_count": total_count - success_count,
                "avg_retry_count": round(total_retry_count / total_count, 2)
            },
            "physical_metrics": {
                "avg_seam_length": round(avg_seam, 4),
                "avg_robot_distance": round(avg_dist, 4),
                "total_seam_welded": round(sum(seam_lengths), 2)
            },
            "distributions": {
                "errors": error_distribution,
                "procedures": procedure_usage,
                "positions": pos_counts
            }
        }

    def get_correlation_analysis(self, device_ids: Optional[List[str]], start_date: date, end_date: date, run_type: Optional[int] = None):
        """Analyze correlation between physical metrics and success rate"""
        query = """
                SELECT start_point_distance, seam_length, task_welding_result, result_message_records, run_type 
                FROM welding_tasks
                WHERE welding_date >= ?
                  AND welding_date <= ?
                  AND start_point_distance IS NOT NULL
                """
        params = [start_date.isoformat(), end_date.isoformat()]

        if device_ids:
            placeholders = ','.join(['?'] * len(device_ids))
            query += f" AND device_id IN ({placeholders})"
            params.extend(device_ids)

        if run_type is not None:
            query += " AND run_type = ?"
            params.append(run_type)

        cur = self.conn.execute(query, params)
        rows = cur.fetchall()

        rows = self._filter_valid_tasks(rows)

        if not rows:
            return {"data": [], "summary": {}}

        distance_buckets = defaultdict(lambda: {"total": 0, "success": 0})

        for row in rows:
            distance = row['start_point_distance']
            bucket = int(distance / 100) * 100
            distance_buckets[bucket]["total"] += 1
            if row['task_welding_result'] == 'succeed':
                distance_buckets[bucket]["success"] += 1

        correlation_data = []
        for distance, counts in sorted(distance_buckets.items()):
            if counts["total"] >= 3:
                success_rate = (counts["success"] / counts["total"] * 100) if counts["total"] > 0 else 0
                correlation_data.append({
                    "distance": distance,
                    "success_rate": round(success_rate, 2),
                    "count": counts["total"]
                })

        return {
            "data": correlation_data,
            "summary": {
                "total_samples": len(rows),
                "buckets": len(correlation_data)
            }
        }

    def get_position_analysis(self, device_ids: Optional[List[str]], start_date: date, end_date: date, run_type: Optional[int] = None):
        """Analyze success rate by welding position"""
        query = """
                SELECT welding_position, task_welding_result, result_message_records, run_type
                FROM welding_tasks
                WHERE welding_date >= ?
                  AND welding_date <= ?
                """
        params = [start_date.isoformat(), end_date.isoformat()]

        if device_ids:
            placeholders = ','.join(['?'] * len(device_ids))
            query += f" AND device_id IN ({placeholders})"
            params.extend(device_ids)

        if run_type is not None:
            query += " AND run_type = ?"
            params.append(run_type)

        cur = self.conn.execute(query, params)
        rows = cur.fetchall()

        rows = self._filter_valid_tasks(rows)

        position_stats = defaultdict(lambda: {"total": 0, "success": 0})

        for row in rows:
            pos = row['welding_position'] or "未知"
            position_stats[pos]["total"] += 1
            if row['task_welding_result'] == 'succeed':
                position_stats[pos]["success"] += 1

        result = {}
        for pos, counts in position_stats.items():
            success_rate = (counts["success"] / counts["total"] * 100) if counts["total"] > 0 else 0
            result[pos] = {
                "total_count": counts["total"],
                "success_count": counts["success"],
                "success_rate": round(success_rate, 2)
            }

        return result

    def get_error_analysis(self, device_ids: Optional[List[str]], start_date: date, end_date: date, run_type: Optional[int] = None):
        """Analyze error patterns and their impact"""
        query = """
                SELECT error_class, task_welding_result, retry_count, result_message_records, run_type
                FROM welding_tasks
                WHERE welding_date >= ?
                  AND welding_date <= ?
                  AND error_class IS NOT NULL
                  AND error_class != ''
                """
        params = [start_date.isoformat(), end_date.isoformat()]

        if device_ids:
            placeholders = ','.join(['?'] * len(device_ids))
            query += f" AND device_id IN ({placeholders})"
            params.extend(device_ids)

        if run_type is not None:
            query += " AND run_type = ?"
            params.append(run_type)

        cur = self.conn.execute(query, params)
        rows = cur.fetchall()

        rows = self._filter_valid_tasks(rows)

        error_stats = defaultdict(lambda: {"count": 0, "avg_retry": 0, "retries": []})

        def parse_list(data):
            if not data:
                return []
            if isinstance(data, str):
                try:
                    return json.loads(data)
                except:
                    return [data]
            return data

        for row in rows:
            errors = parse_list(row['error_class'])
            for error in errors:
                error_stats[error]["count"] += 1
                error_stats[error]["retries"].append(row['retry_count'] or 0)

        result = {}
        for error, stats in error_stats.items():
            avg_retry = sum(stats["retries"]) / len(stats["retries"]) if stats["retries"] else 0
            result[error] = {
                "count": stats["count"],
                "avg_retry": round(avg_retry, 2)
            }

        return result

    def get_daily_trends(self, device_ids: Optional[List[str]], start_date: date, end_date: date, run_type: Optional[int] = None):
        """Analyze daily success rate trends separated by position and device type"""
        query = """
                SELECT welding_position, \
                       start_point_distance, \
                       end_point_distance, \
                       task_welding_result,
                       result_message_records, \
                       device_type, \
                       welding_id, \
                       device_id, \
                       run_type, \
                       welding_date
                FROM welding_tasks
                WHERE welding_date >= ?
                  AND welding_date <= ?
                  AND welding_position IN ('立焊', '横焊')
                  AND start_point_distance IS NOT NULL AND start_point_distance > 0
                  AND end_point_distance IS NOT NULL AND end_point_distance > 0
                """
        params = [start_date.isoformat(), end_date.isoformat()]

        if device_ids:
            placeholders = ','.join(['?'] * len(device_ids))
            query += f" AND device_id IN ({placeholders})"
            params.extend(device_ids)

        if run_type is not None:
            query += " AND run_type = ?"
            params.append(run_type)

        cur = self.conn.execute(query, params)
        rows = cur.fetchall()

        rows = self._filter_valid_tasks(rows)

        if not rows:
            return {
                "立焊_UR7e": [], "立焊_UR12e": [],
                "横焊_UR7e": [], "横焊_UR12e": []
            }

        trend_accumulator = {
            "立焊_UR7e": defaultdict(lambda: {"total": 0, "success": 0, "tasks": []}),
            "立焊_UR12e": defaultdict(lambda: {"total": 0, "success": 0, "tasks": []}),
            "横焊_UR7e": defaultdict(lambda: {"total": 0, "success": 0, "tasks": []}),
            "横焊_UR12e": defaultdict(lambda: {"total": 0, "success": 0, "tasks": []})
        }

        for row in rows:
            position = row['welding_position']
            device_type = row['device_type'] or 'Unknown'
            w_date = row['welding_date']

            if '7e' in device_type.lower():
                device_suffix = 'UR7e'
            elif '12e' in device_type.lower():
                device_suffix = 'UR12e'
            else:
                continue

            key = f"{position}_{device_suffix}"

            start_dist_mm = row['start_point_distance'] * 1000
            end_dist_mm = row['end_point_distance'] * 1000
            max_distance = max(start_dist_mm, end_dist_mm)

            trend_accumulator[key][w_date]["total"] += 1
            if row['task_welding_result'] == 'succeed':
                trend_accumulator[key][w_date]["success"] += 1

            trend_accumulator[key][w_date]["tasks"].append({
                "distance": int(max_distance),
                "welding_id": row['welding_id'],
                "device_id": row['device_id'],
                "result": row['task_welding_result']
            })

        result = {}
        for key in ["立焊_UR7e", "立焊_UR12e", "横焊_UR7e", "横焊_UR12e"]:
            daily_list = []
            for d_str, counts in sorted(trend_accumulator[key].items()):
                success_rate = (counts["success"] / counts["total"] * 100) if counts["total"] > 0 else 0
                daily_list.append({
                    "date": d_str,
                    "success_rate": round(success_rate, 2),
                    "total": counts["total"],
                    "success": counts["success"],
                    "failed": counts["total"] - counts["success"],
                    "tasks": counts["tasks"]
                })
            result[key] = daily_list

        return result

    def get_position_distance_analysis(self, device_ids: Optional[List[str]], start_date: date, end_date: date, run_type: Optional[int] = None):
        """Analyze success rate by max distance for 立焊 and 横焊 positions, separated by device type"""
        query = """
                SELECT welding_position, \
                       start_point_distance, \
                       end_point_distance, \
                       task_welding_result,
                       result_message_records, \
                       device_type, \
                       welding_id, \
                       device_id, \
                       run_type, \
                       welding_date
                FROM welding_tasks
                WHERE welding_date >= ?
                  AND welding_date <= ?
                  AND welding_position IN ('立焊', '横焊')
                  AND start_point_distance IS NOT NULL AND start_point_distance > 0
                  AND end_point_distance IS NOT NULL AND end_point_distance > 0
                """
        params = [start_date.isoformat(), end_date.isoformat()]

        if device_ids:
            placeholders = ','.join(['?'] * len(device_ids))
            query += f" AND device_id IN ({placeholders})"
            params.extend(device_ids)

        if run_type is not None:
            query += " AND run_type = ?"
            params.append(run_type)

        cur = self.conn.execute(query, params)
        rows = cur.fetchall()

        rows = self._filter_valid_tasks(rows)

        if not rows:
            return {
                "立焊_UR7e": [], "立焊_UR12e": [],
                "横焊_UR7e": [], "横焊_UR12e": []
            }

        position_device_data = {
            "立焊_UR7e": defaultdict(lambda: {"total": 0, "success": 0, "tasks": []}),
            "立焊_UR12e": defaultdict(lambda: {"total": 0, "success": 0, "tasks": []}),
            "横焊_UR7e": defaultdict(lambda: {"total": 0, "success": 0, "tasks": []}),
            "横焊_UR12e": defaultdict(lambda: {"total": 0, "success": 0, "tasks": []})
        }

        for row in rows:
            position = row['welding_position']
            device_type = row['device_type'] or 'Unknown'

            if '7e' in device_type.lower() or '7e' in device_type:
                device_suffix = 'UR7e'
            elif '12e' in device_type.lower() or '12e' in device_type:
                device_suffix = 'UR12e'
            else:
                continue

            key = f"{position}_{device_suffix}"

            start_dist_mm = row['start_point_distance'] * 1000
            end_dist_mm = row['end_point_distance'] * 1000
            max_distance = max(start_dist_mm, end_dist_mm)

            bucket = int(max_distance / 20) * 20

            position_device_data[key][bucket]["total"] += 1
            if row['task_welding_result'] == 'succeed':
                position_device_data[key][bucket]["success"] += 1

            position_device_data[key][bucket]["tasks"].append({
                "welding_id": row['welding_id'],
                "device_id": row['device_id'],
                "date": row['welding_date'],
                "result": row['task_welding_result'],
                "distance": round(max_distance, 2)
            })

        result = {}
        for key in ["立焊_UR7e", "立焊_UR12e", "横焊_UR7e", "横焊_UR12e"]:
            chart_data = []
            for distance, counts in sorted(position_device_data[key].items()):
                if counts["total"] >= 3:
                    success_rate = (counts["success"] / counts["total"] * 100) if counts["total"] > 0 else 0
                    chart_data.append({
                        "distance": distance,
                        "success_rate": round(success_rate, 2),
                        "total": counts["total"],
                        "success": counts["success"],
                        "failed": counts["total"] - counts["success"],
                        "tasks": counts["tasks"]
                    })
            result[key] = chart_data

        return result

    def get_retry_coverage_analysis(self, device_ids: Optional[List[str]], start_date: date, end_date: date, run_type: Optional[int] = None):
        """Calculate cumulative coverage for each retry attempt by device type and position"""
        query = """
                SELECT device_type, welding_position, retry_count, task_welding_result, result_message_records, run_type
                FROM welding_tasks
                WHERE welding_date >= ?
                  AND welding_date <= ?
                  AND welding_position IN ('立焊', '横焊')
                """
        params = [start_date.isoformat(), end_date.isoformat()]

        if device_ids:
            placeholders = ','.join(['?'] * len(device_ids))
            query += f" AND device_id IN ({placeholders})"
            params.extend(device_ids)

        if run_type is not None:
            query += " AND run_type = ?"
            params.append(run_type)

        cur = self.conn.execute(query, params)
        rows = cur.fetchall()

        rows = self._filter_valid_tasks(rows)

        if not rows:
            return {
                "UR7e_横焊": [], "UR7e_立焊": [],
                "UR12e_横焊": [], "UR12e_立焊": []
            }

        categories = {
            "UR7e_横焊": defaultdict(lambda: {"total": 0, "success": 0}),
            "UR7e_立焊": defaultdict(lambda: {"total": 0, "success": 0}),
            "UR12e_横焊": defaultdict(lambda: {"total": 0, "success": 0}),
            "UR12e_立焊": defaultdict(lambda: {"total": 0, "success": 0})
        }

        for row in rows:
            device_type = row['device_type'] or 'Unknown'
            position = row['welding_position']
            retry = int(row['retry_count'])

            if '7e' in device_type.lower() or '7e' in device_type:
                device_prefix = 'UR7e'
            elif '12e' in device_type.lower() or '12e' in device_type:
                device_prefix = 'UR12e'
            else:
                continue

            key = f"{device_prefix}_{position}"
            categories[key][retry]["total"] += 1
            if row['task_welding_result'] == 'succeed':
                categories[key][retry]["success"] += 1

        result = {}
        for category_key in ["UR7e_横焊", "UR7e_立焊", "UR12e_横焊", "UR12e_立焊"]:
            stats = categories[category_key]
            coverage_data = []
            cumulative_coverage = 0

            for retry_num in range(1, 6):
                if retry_num not in stats or stats[retry_num]["total"] == 0:
                    coverage_data.append({
                        "retry": f"{retry_num}次",
                        "retry_num": retry_num,
                        "success_rate": 0,
                        "coverage": round(cumulative_coverage, 2),
                        "total": 0,
                        "success": 0
                    })
                    continue

                total = stats[retry_num]["total"]
                success = stats[retry_num]["success"]
                success_rate = (success / total * 100) if total > 0 else 0

                if retry_num == 1:
                    cumulative_coverage = success_rate
                else:
                    remaining = 100 - cumulative_coverage
                    incremental = remaining * (success_rate / 100)
                    cumulative_coverage += incremental

                coverage_data.append({
                    "retry": f"{retry_num}次",
                    "retry_num": retry_num,
                    "success_rate": round(success_rate, 2),
                    "coverage": round(cumulative_coverage, 2),
                    "total": total,
                    "success": success
                })

            result[category_key] = coverage_data

        return result

    def get_error_hierarchy(self, device_ids: Optional[List[str]], start_date: date, end_date: date, run_type: Optional[int] = None):
        """Get hierarchical error structure: position -> device -> procedure -> error_class -> tip_message"""
        query = """
                SELECT device_id, device_type, welding_position, welding_id,
                       procedure_name, error_class, tip_message, 
                       result_message_records, run_type
                FROM welding_tasks
                WHERE welding_date >= ?
                  AND welding_date <= ?
                  AND welding_position IN ('立焊', '横焊')
                  AND error_class IS NOT NULL
                  AND error_class != ''
                """
        params = [start_date.isoformat(), end_date.isoformat()]

        if device_ids:
            placeholders = ','.join(['?'] * len(device_ids))
            query += f" AND device_id IN ({placeholders})"
            params.extend(device_ids)

        if run_type is not None:
            query += " AND run_type = ?"
            params.append(run_type)

        cur = self.conn.execute(query, params)
        rows = cur.fetchall()

        # Filter out invalid tasks
        rows = self._filter_valid_tasks(rows)

        def parse_list(data):
            if not data:
                return []
            if isinstance(data, str):
                try:
                    return json.loads(data)
                except:
                    return [data] if data else []
            return data if isinstance(data, list) else [data]

        # Build hierarchy: position -> device -> procedure -> error -> tip_message
        hierarchy = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: {
            'count': 0,
            'tip_messages': defaultdict(lambda: {'count': 0, 'welding_ids': []})
        }))))

        for row in rows:
            device_type = row['device_type'] or 'Unknown'
            position = row['welding_position']
            device_id = row['device_id']
            welding_id = row['welding_id']

            # Determine device type suffix
            if '7e' in device_type.lower():
                device_suffix = 'UR7e'
            elif '12e' in device_type.lower():
                device_suffix = 'UR12e'
            else:
                continue

            position_key = f"{position}_{device_suffix}"

            procedures = parse_list(row['procedure_name'])
            errors = parse_list(row['error_class'])
            tips = parse_list(row['tip_message'])

            # Ensure all lists have same length by padding with empty strings
            max_len = max(len(procedures), len(errors), len(tips))
            procedures = procedures + [''] * (max_len - len(procedures))
            errors = errors + [''] * (max_len - len(errors))
            tips = tips + [''] * (max_len - len(tips))

            # Build the hierarchy
            for proc, err, tip in zip(procedures, errors, tips):
                if not proc or not err:
                    continue

                proc = proc.strip() if proc else 'Unknown Procedure'
                err = err.strip() if err else 'Unknown Error'
                tip = tip.strip() if tip else 'No message'

                # Increment error count
                hierarchy[position_key][device_id][proc][err]['count'] += 1

                # Add tip message
                hierarchy[position_key][device_id][proc][err]['tip_messages'][tip]['count'] += 1
                if welding_id not in hierarchy[position_key][device_id][proc][err]['tip_messages'][tip]['welding_ids']:
                    hierarchy[position_key][device_id][proc][err]['tip_messages'][tip]['welding_ids'].append(welding_id)

        # Convert defaultdicts to regular dicts for JSON serialization
        result = {}
        for position in hierarchy:
            result[position] = {}
            for device in hierarchy[position]:
                result[position][device] = {}
                for procedure in hierarchy[position][device]:
                    result[position][device][procedure] = {}
                    for error in hierarchy[position][device][procedure]:
                        result[position][device][procedure][error] = {
                            'count': hierarchy[position][device][procedure][error]['count'],
                            'tip_messages': dict(hierarchy[position][device][procedure][error]['tip_messages'])
                        }

        return result

    def close(self):
        self.conn.close()


if __name__ == '__main__':
    analyzer = DataAnalyzer()
    start = date(2026, 1, 15)
    end = date(2026, 1, 15)

    print("--- Testing Devices ---")
    print(analyzer.get_all_devices())

    print("\n--- Testing Metrics ---")
    print(analyzer.get_welding_metrics(None, start, end))

    print("\n--- Testing Reliability ---")
    print(analyzer.get_full_analysis(None, start, end))

    print("\n--- Testing Daily Trends ---")
    print(analyzer.get_daily_trends(None, start, end))

    print("\n--- Testing Correlation ---")
    print(analyzer.get_correlation_analysis(None, start, end))

    print("\n--- Testing Position-Distance Analysis ---")
    print(analyzer.get_position_distance_analysis(None, start, end))

    analyzer.close()