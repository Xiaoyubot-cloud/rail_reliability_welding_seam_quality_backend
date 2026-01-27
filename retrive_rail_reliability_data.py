import os
import subprocess
from datetime import datetime, timedelta
import re
import math

TARGET_DIR = "C:/Users/yinch/Documents/loki_tool/data/"

class CaseParser:
    def __init__(self, file_path, device_id):
        self.file_path = file_path
        self.welding_records = {}
        self.device_id = device_id
        self.device_types = {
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

    # -------------------------------------------------
    # Record template (ALL parameters preserved)
    # -------------------------------------------------
    def _new_record(self, welding_id):
        return {
            "device_id": self.device_id,
            "device_type": self.device_types[self.device_id],
            "welding_id": welding_id,
            "welding_date":None,
            "run_type":0,
            "seam_length": None,

            "welding_position": "",
            "procedure_name": [],

            "task_welding_result": "",
            "welding_result_records":[],
            "error_class": [],
            "tip_message":[],
            "result_message_records": [],
            "seam_end_message": [],
            "retry_count":0,

            "poses_valid": False,

            "start_point": None,
            "start_point_distance": None,
            "start_point_orientation": None,
            "end_point": None,
            "end_point_distance": None,
            "end_point_orientation": None,
            "robot_position": None,
            "process_name": "",
        }

    def _get_record(self, welding_id):
        if welding_id not in self.welding_records:
            self.welding_records[welding_id] = self._new_record(welding_id)
        return self.welding_records[welding_id]

    def _parse_log_time(self, line):
        match = re.search(r"\[(\d+\.\d+|\d+)\]", line)
        if not match:
            return None

        ts = float(match.group(1))
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
    # -------------------------------------------------
    # Main parser
    # -------------------------------------------------
    def run(self):
        if not os.path.exists(self.file_path):
            print(f"[ERROR] 找不到日志文件: {self.file_path}")
            return

        welding_id_pattern = re.compile(r"welding_(\d+)")
        path_length_pattern = re.compile(
            r"path_length=([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)"
        )

        pose_pattern = re.compile(
            r"position=geometry_msgs\.msg\.Point\("
            r"x=([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?), "
            r"y=([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?), "
            r"z=([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\), "
            r"orientation=geometry_msgs\.msg\.Quaternion\("
            r"x=([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?), "
            r"y=([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?), "
            r"z=([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?), "
            r"w=([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\)"
        )

        with open(self.file_path, "r", encoding="utf-8", errors="ignore") as f:
            for raw_line in f:
                line = raw_line.strip()

                # -------------------------------------------------
                # Extract welding_id from ANY line
                # -------------------------------------------------
                id_match = welding_id_pattern.search(line)
                if not id_match:
                    continue

                welding_id = f"welding_{id_match.group(1)}"
                record = self._get_record(welding_id)
                if record["welding_date"] is None:
                    record["welding_date"] = self._parse_log_time(line)

                # -------------------------------------------------
                # path_length
                # -------------------------------------------------
                if "path_length=" in line:
                    m = path_length_pattern.search(line)
                    if m:
                        record["seam_length"] = float(m.group(1))
                    match = re.search(r"procedure_name='([^']+)'", line, re.DOTALL)
                    if match:
                        record["process_name"] = match.group(1)
                elif "WeldingTaskRecord" in line:
                    match = re.search(r"procedure_name='([^']+)'", line, re.DOTALL)
                    if match:
                        record["process_name"] = match.group(1)
                elif "run_type" in line:
                    match = re.search(r'run_type=(\d+)', line, re.DOTALL)
                    if match:
                        record["run_type"] = int(match.group(1))
                elif "baselink path is" in line:
                    poses = []
                    for m in pose_pattern.finditer(line):
                        x, y, z, qx, qy, qz, qw = map(float, m.groups())
                        poses.append({
                            "position": (x, y, z),
                            "orientation": (qx, qy, qz, qw)
                        })

                    if len(poses) >= 2 and record["end_point"] is None:
                        record["start_point"] = poses[0]["position"]
                        record["start_point_orientation"] = poses[0]["orientation"]
                        record["end_point"] = poses[-1]["position"]
                        record["end_point_orientation"] = poses[-1]["orientation"]
                        record["poses_valid"] = True
                        if self.device_types[self.device_id] == 'ur12e':
                            record["start_point_distance"] = record["start_point"][0]
                            record["end_point_distance"] = record["end_point"][0]
                        else:
                            record["start_point_distance"] = abs(record["start_point"][1])
                            record["end_point_distance"] = abs(record["end_point"][1])
                    else:
                        record["poses_valid"] = False
                    if record["seam_length"] is None and record["end_point"] is not None and record["start_point"] is not None:
                        record["seam_length"] = math.dist(record["start_point"], record["end_point"])
                elif "焊道与竖直方向夹角" in line:
                    result = float(line.split(" ")[-2].strip())
                    if 10 > float(result) > -10:
                        welding_position = '立焊'
                    elif 100 > float(result) > 80:
                        welding_position = '横焊'
                    else:
                        welding_position = "超出焊接范围"
                    record['welding_position'] = welding_position
                elif "if_facing" in line and "if_on_rail" in line:
                    record["robot_position"] = line.split(" ")[-1]
                elif record['welding_position'] == "" and record['start_point'] is not None and record['end_point'] is not None:
                    verticle = abs(record['start_point'][2] - record['end_point'][2])
                    horizon = max(abs(record['start_point'][1] - record['end_point'][1]), abs(record['end_point'][0] - record['start_point'][0]))
                    if verticle > horizon:
                        welding_position = '立焊'
                    elif verticle < horizon:
                        welding_position = '横焊'
                    else:
                        welding_position = "超出焊接范围"
                    record['welding_position'] = welding_position
                elif "ProcedureResult" in line and "WeldingTaskResult" in line:
                    # -------- ProcedureResult --------
                    proc_match = re.search(
                        r"ProcedureResult\("
                        r".*?tip_msg='([^']+)'"
                        r".*?error_class='([^']+)'"
                        r".*?procedure_name='([^']+)'"
                        r".*?\)",
                        line,
                        re.DOTALL
                    )
                    if proc_match:
                        record["tip_message"].append(proc_match.group(1))
                        record["error_class"].append(proc_match.group(2))
                        record["procedure_name"].append(proc_match.group(3))
                    # -------- WeldingTaskResult --------
                    task_match = re.search(
                        r"task result:\s*WeldingTaskResult\(success=(True|False)",
                        line
                    )

                    if task_match:
                        if task_match.group(1) == "True":
                            welding_result = 'succeed'
                        else:
                            welding_result = 'failed'
                        record["welding_result_records"].append(welding_result)
                        record["task_welding_result"] = record.get("welding_result_records", 'failed')[-1]
                elif "任务结束返回" in line:
                    record["result_message_records"].append(line.split(" ")[-1])
                    record["retry_count"] = len(record["result_message_records"])
                    if not record.get("welding_result_records"):
                        print("update task welding result value...")
                        record["task_welding_result"] = "succeed" if record.get("result_message_records")[-1] == "Success" else "failed"
                elif "任务不存在，更新状态" in line or "任务存在，不更新状态" in line:
                    record["seam_end_message"].append(line.split("：")[0].split(" ")[-1])


        print("\n[OK] Parsing completed")

    def dump(self):
        for k, v in self.welding_records.items():
            print(k, v)

    def print_info(self):
        print("\n========= 日志解析结果 =========")
        for key, value in self.welding_records.items():
            print(key, value)



def query_loki_by_service_device(service_name, hostname, input_date):
    """按 service_name 和 deviceid 查询日志（不关心 host_name）"""
    env = os.environ.copy()
    env["LOKI_ADDR"] = "https://loki.xiaoyubot.com"
    logcli_exec = "C:/Users/yinch/Documents/loki_tool/logcli-windows-amd64.exe"

    output_dir = os.path.join(TARGET_DIR, service_name, hostname)
    os.makedirs(output_dir, exist_ok=True)

    output_file = os.path.join(output_dir, f"{input_date}.log")

    final_cmd = [
        logcli_exec,
        "query",
        "--timezone=UTC",
        f"--from={input_date}T00:00:00Z",
        f"--to={input_date}T23:59:59Z",
        "--output=default",
        "--limit=2000",
        "--parallel-max-workers=4",
        "--forward",
        "--no-labels",
        "--quiet",
        f'{{service_name="{service_name}", hostname="{hostname}"}}'
    ]

    print(f"[QUERY] 查询 service: {service_name}, device: {hostname}")
    with open(output_file, 'w', encoding='utf-8') as ff:
        try:
            subprocess.run(
                final_cmd,
                env=env,
                text=True,
                check=True,
                timeout=120,
                stdout=ff,
                stderr=subprocess.PIPE
            )
            print(f"[OK] 日志保存至: {output_file}")
        except subprocess.CalledProcessError as e:
            print(f"[ERROR] 查询失败: {e.stderr[:500]}")
        except subprocess.TimeoutExpired:
            print("[WARN] 查询超时")

    if os.path.getsize(output_file) == 0:
        print("[WARN] 查询结果为空")
    return output_file


if __name__ == '__main__':
    # 查询昨天日志
    date_str = (datetime.now() - timedelta(days=0)).strftime("%Y-%m-%d")

    # ===== service_name + deviceid 查询 =====
    service_name_device = "welding"
    hostname = "A1-47"
    log_file = query_loki_by_service_device(service_name_device, hostname, date_str)

    if os.path.exists(log_file) and os.path.getsize(log_file) > 0:
        parser = CaseParser(log_file, hostname)
        parser.run()
        parser.print_info()
