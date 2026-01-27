from sqlalchemy import Column, Integer, String, DateTime, Text, Float, Boolean, Date
from database import Base
from sqlalchemy.sql import func
from datetime import datetime

class WeldingQualityCombined(Base):
    """Combined table for welding quality records with seam data"""
    __tablename__ = 'welding_quality_combined'

    id = Column(Integer, primary_key=True)
    robot_name = Column(String(50))
    device_type = Column(String(10), index=True)  # UR7e or UR12e
    task_id = Column(String(100))
    welding_type = Column(String(50))
    welding_status = Column(Integer)
    error_message = Column(Text)
    seam_procedure_readable_string = Column(Text)
    # New columns extracted from seam_procedure_readable_string
    process_name = Column(String(100))  # e.g., "28-角接-立焊-焊脚10"
    process_type = Column(String(20))   # e.g., "标准"
    connection_type = Column(String(20))  # e.g., "角接"
    welding_position = Column(String(20))  # e.g., "立焊" or "横焊"
    rounding_type = Column(String(20))   # e.g., "无包角", "前包角", "后包角", "前后包角"
    welding_layer = Column(String(20))   # e.g., "单层单道", "多层多道"
    company_id = Column(Integer, index=True)
    record_time = Column(DateTime, index=True)
    eval_result = Column(Integer)  # 1 = unqualified, 2 = qualified
    eval_result_type = Column(String(50))
    created_at = Column(DateTime, default=func.current_timestamp())

    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'robot_name': self.robot_name,
            'device_type': self.device_type,
            'task_id': self.task_id,
            'welding_type': self.welding_type,
            'welding_status': self.welding_status,
            'error_message': self.error_message,
            'seam_procedure_readable_string': self.seam_procedure_readable_string,
            'process_name': self.process_name,
            'process_type': self.process_type,
            'connection_type': self.connection_type,
            'welding_position': self.welding_position,
            'rounding_type': self.rounding_type,
            'welding_layer': self.welding_layer,
            'company_id': self.company_id,
            'record_time': self.record_time.isoformat() if self.record_time else None,
            'eval_result': self.eval_result,
            'eval_result_type': self.eval_result_type,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    @property
    def is_qualified(self):
        """Check if record is qualified (eval_result = 1)"""
        return self.eval_result == 1

    @property
    def position(self):
        """Extract welding position from seam_procedure_readable_string (fallback)"""
        if not self.seam_procedure_readable_string:
            return '未知'
        if '横焊' in self.seam_procedure_readable_string:
            return '横焊'
        elif '立焊' in self.seam_procedure_readable_string:
            return '立焊'
        return '未知'

    @property
    def location(self):
        """Extract location (UR7e/UR12e) from robot_name"""
        # Use device type mapping
        device_types = {
            # ur7e 系列
            "A1-3": "UR7e", "A1-6": "UR7e", "A1-9": "UR7e", "A1-8": "UR7e",
            "A1-17": "UR7e", "A1-13": "UR7e", "A1-18": "UR7e", "A1-23": "UR7e",
            "A1-29": "UR7e", "A1-22": "UR7e", "A1-30": "UR7e", "A1-27": "UR7e",
            "A1-33": "UR7e", "A1-25": "UR7e", "A1-24": "UR7e", "A1-26": "UR7e",
            # ur12e 系列
            "A1-32": "UR12e", "A1-34": "UR12e", "A1-35": "UR12e", "A1-28": "UR12e",
            "A1-41": "UR12e", "A1-51": "UR12e", "A1-36": "UR12e", "A1-42": "UR12e",
            "A1-44": "UR12e", "A1-47": "UR12e", "A1-48": "UR12e", "A1-49": "UR12e"
        }
        if self.robot_name in device_types:
            return device_types[self.robot_name]

        # Fallback: try to extract from procedure string
        if self.seam_procedure_readable_string:
            if 'UR7e' in self.seam_procedure_readable_string:
                return 'UR7e'
            elif 'UR12e' in self.seam_procedure_readable_string:
                return 'UR12e'
        return None

    @property
    def combined_key(self):
        """Get combined position_location key"""
        location = self.location
        return f"{self.position}_{location}" if location else self.position


class QualitySyncLog(Base):
    """Tracks sync status for welding_quality_combined table from remote API"""
    __tablename__ = "quality_sync_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(50), index=True, nullable=True)  # NULL means all devices
    company_id = Column(Integer, index=True, nullable=False)
    start_date = Column(Date, index=True, nullable=False)
    end_date = Column(Date, index=True, nullable=False)
    filter_empty_imgs = Column(Integer, nullable=False)
    seam_quality_eval = Column(Integer, nullable=False)
    eval_result = Column(Integer, nullable=False)
    last_page_synced = Column(Integer, default=0, nullable=False)
    total_records_synced = Column(Integer, default=0, nullable=False)
    sync_status = Column(String(20), default='in_progress')  # in_progress, completed, failed
    sync_message = Column(String(500))
    app_type = Column(String(50), default='unknown', index=True)  # 'rail_reliability' or 'welding_seam'
    created_at = Column(DateTime, default=func.current_timestamp(), nullable=False)
    updated_at = Column(DateTime, default=func.current_timestamp(), onupdate=func.current_timestamp(), nullable=False)

    def __repr__(self):
        return f"<QualitySyncLog(device_id={self.device_id}, company_id={self.company_id}, start_date={self.start_date}, end_date={self.end_date}, status={self.sync_status})>"

    def extract_corner_classification(self):
        """Extract corner classification from seam_procedure_readable_string"""
        if not self.seam_procedure_readable_string:
            return '未知'

        import re
        # Extract 前包角 and 后包角 values
        front_corner = re.search(r'前包角[:：]\s*([^,，\n]+)', self.seam_procedure_readable_string)
        back_corner = re.search(r'后包角[:：]\s*([^,，\n]+)', self.seam_procedure_readable_string)

        front_value = front_corner.group(1).strip() if front_corner else None
        back_value = back_corner.group(1).strip() if back_corner else None

        # Classification rules:
        if front_value == '无' and back_value == '无':
            return '无包角'
        elif front_value and front_value != '无' and back_value == '无':
            return '前包角'
        elif front_value and front_value != '无' and back_value and back_value != '无':
            return '前后包角'
        elif (front_value == '无' or not front_value) and back_value and back_value != '无':
            return '后包角'
        return '未知'

    def extract_layer_classification(self):
        """Extract layer classification from seam_procedure_readable_string"""
        if not self.seam_procedure_readable_string:
            return '未知'

        import re
        layers = re.search(r'焊接层数[:：]\s*(\d+)', self.seam_procedure_readable_string)
        tracks = re.search(r'焊接道数[:：]\s*(\d+)', self.seam_procedure_readable_string)

        layer_value = int(layers.group(1)) if layers else None
        track_value = int(tracks.group(1)) if tracks else None

        if layer_value == 1 and track_value == 1:
            return '单层单道'
        elif layer_value and layer_value != 1 and track_value and track_value != 1:
            return '多层多道'
        return '未知'
