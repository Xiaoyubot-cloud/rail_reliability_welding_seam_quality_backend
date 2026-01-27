from sqlalchemy import Column, Integer, String, DateTime, Text, Float, Date, Boolean
from database import Base
from sqlalchemy.sql import func

class WeldingTask(Base):
    """Rail reliability welding task data from Loki logs"""
    __tablename__ = 'welding_tasks'

    id = Column(Integer, primary_key=True, autoincrement=True)
    welding_id = Column(String(100), unique=True)
    device_id = Column(String(50))
    device_type = Column(String(20))
    welding_date = Column(Date)
    run_type = Column(Integer)
    seam_length = Column(Float)
    welding_position = Column(String(20))
    robot_position = Column(String(50))
    task_welding_result = Column(String(50))
    welding_result_records = Column(Text)
    result_message_records = Column(Text)
    seam_end_message = Column(Text)
    retry_count = Column(Integer, default=0)
    procedure_name = Column(Text)
    error_class = Column(Text)
    tip_message = Column(Text)
    poses_valid = Column(Boolean)
    start_point = Column(Text)
    start_point_distance = Column(Float)
    start_point_orientation = Column(Text)
    end_point = Column(Text)
    end_point_distance = Column(Float)
    end_point_orientation = Column(Text)
    process_name = Column(Text)

class SyncLog(Base):
    """Logs sync status for rail reliability data (non-quality)"""
    __tablename__ = "sync_logs"

    id = Column(Integer, primary_key=True)
    device_id = Column(String(50), nullable=False)
    sync_date = Column(Date, nullable=False)
    # sync_status, total_records, created_at and updated_at removed - not in actual database schema
