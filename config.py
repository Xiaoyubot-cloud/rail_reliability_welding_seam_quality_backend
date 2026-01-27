import os

HOST = "https://gateway.xiaoyubot.com"
Query_Alert_Record = "/api.json?action=xiaoyu-api.operation.alert.queryAlertConfig"
Query_Procedures = "/api.json?action=xiaoyu-api.operation.welding.queryWeldingProcedureGroup"
Query_Robots = "/api.json?action=xiaoyu-api.operation.data.queryRobot"
Query_Config = "/api.json?action=xiaoyu-api.app.queryConfig"
Query_Manual = "/api.json?action=xiaoyu-api.operation.manual.queryManual"
Query_ConfigV2 = "/api.json?action=xiaoyu-api.operation.manual.getConfigV2"
Query_UserPermission = "/api.json?action=xiaoyu-api.operation.user.queryUserPermission"
Query_Company = "/api.json?action=xiaoyu-api.operation.company.query"
headers = {
    "source": "internal-script",
    "Authorization": "Bearer eyJhbGciOiJIUzUxMiJ9.eyJzdWIiOiJ7XCJjb21wYW55SWRcIjoxLFwiYXBwVHlwZVwiOlwiSU5URVJOQUxfQVBQXCIsXCJ1c2VyVHlwZVwiOlwiZmVpc2h1XCIsXCJ1c2VySWRcIjoyMCxcInVzZXJuYW1lXCI6XCLlkajpk7blt51cIn0iLCJpYXQiOjE3NjgxODYxODEsImV4cCI6MTc2ODc5MDk4MX0.q3CIM7RA3fDpFIAt6Vg7cZsUE30CIlsP5HXy6dLWQAD2xbI5EmtCmOJWNBz3YGBCF7RjaXU0pFrUkvVLt9QVEA"
}

SSID = "A1-X-M"
password = "20230202"
XiaoyuSSID = "XiaoyuGuest"
COMPANY_IDS = {"玉田杭萧":"2","巨来科技":"3","工艺测试专用":"4","华诚博远":"7"}
GROUP_TAGS = ["gapInterval", "roundingDirection"]
MESSAGE_DETAILS = {
    "typedefs": [
        {
            "type": "xiaoyu_welding_interfaces/WeldingCycle",
            "fieldnames": [
                "_cycle_id",
                "_task_id",
                "_procedure_id",
                "_fittable_gap_start",
                "_fittable_gap_end",
                "_direction",
                "_rounding",
                "_welding_fragments"
            ],
            "fieldtypes": [
                "string",
                "string",
                "string",
                "float",
                "float",
                "string",
                "string",
                "xiaoyu_welding_interfaces/WeldingFragment"
            ],
            "fieldarraylen": [
                -1,
                -1,
                -1,
                -1,
                -1,
                -1,
                -1,
                0
            ],
            "examples": [
                "",
                "",
                "",
                "0.0",
                "0.0",
                "",
                "",
                "[]"
            ],
            "constnames": [
                "FITTABLE_GAP_END__DEFAULT",
                "FITTABLE_GAP_START__DEFAULT",
                "SLOT_TYPES",
                "cycle_id",
                "direction",
                "fittable_gap_end",
                "fittable_gap_start",
                "procedure_id",
                "rounding",
                "task_id",
                "welding_fragments"
            ],
            "constvalues": [
                "0.0",
                "0.0",
                "(<rosidl_parser.definition.UnboundedString object at 0xffff7005ab40>, <rosidl_parser.definition.UnboundedString object at 0xffff7005ada0>, <rosidl_parser.definition.UnboundedString object at 0xffff7005ad00>, <rosidl_parser.definition.BasicType object at 0xffff6c226ec0>, <rosidl_parser.definition.BasicType object at 0xffff6c226ef0>, <rosidl_parser.definition.UnboundedString object at 0xffff7005ad40>, <rosidl_parser.definition.UnboundedString object at 0xffff7005ab80>, <rosidl_parser.definition.UnboundedSequence object at 0xffff6c226f50>)",
                "",
                "",
                "0.0",
                "0.0",
                "",
                "",
                "",
                "[]"
            ]
        },
        {
            "type": "xiaoyu_welding_interfaces/WeldingFragment",
            "fieldnames": [
                "_seam_id",
                "_type",
                "_layer_pass_id",
                "_start_point_offset",
                "_end_point_offset",
                "_welding_config"
            ],
            "fieldtypes": [
                "string",
                "string",
                "string",
                "geometry_msgs/Point",
                "geometry_msgs/Point",
                "xiaoyu_welding_interfaces/WeldingConfig"
            ],
            "fieldarraylen": [
                -1,
                -1,
                -1,
                -1,
                -1,
                -1
            ],
            "examples": [
                "",
                "",
                "",
                "{}",
                "{}",
                "{}"
            ],
            "constnames": [
                "SLOT_TYPES",
                "TYPE_ARC_INIT_TERMINATE",
                "TYPE_INIT_ARC",
                "TYPE_REGULAR",
                "TYPE_ROUNDING",
                "TYPE_TERMINATE_ARC",
                "end_point_offset",
                "layer_pass_id",
                "seam_id",
                "start_point_offset",
                "type",
                "welding_config"
            ],
            "constvalues": [
                "(<rosidl_parser.definition.UnboundedString object at 0xffff7005ae60>, <rosidl_parser.definition.UnboundedString object at 0xffff7005af00>, <rosidl_parser.definition.UnboundedString object at 0xffff7005ae80>, <rosidl_parser.definition.NamespacedType object at 0xffff6c2276d0>, <rosidl_parser.definition.NamespacedType object at 0xffff6c227700>, <rosidl_parser.definition.NamespacedType object at 0xffff6c227730>)",
                "ARC_INIT_TERMINATE",
                "INIT_ARC",
                "REGULAR",
                "ROUNDING",
                "TERMINATE_ARC",
                "geometry_msgs.msg.Point(x=0.0, y=0.0, z=0.0)",
                "",
                "",
                "geometry_msgs.msg.Point(x=0.0, y=0.0, z=0.0)",
                "",
                "xiaoyu_welding_interfaces.msg.WeldingConfig(welding_speed=0.0, welder_control_config=xiaoyu_welder_msgs.msg.WelderControlConfig(weld_program_number=8, unified_welding_voltage=False, current=0.0, voltage=0.0, voltage_ratio=1.0, close_arc_wait_duration=0.0), seam_offsets=xiaoyu_welding_interfaces.msg.SeamOffsets(seam_start_extend_x=0.0, seam_end_extend_x=0.0, seam_offset_y=0.0, seam_offset_z=0.0, welding_start_point_offset_x=0.0, welding_start_point_offset_y=0.0, welding_start_point_offset_z=0.0), weaving_params=xiaoyu_welding_interfaces.msg.WeavingParams(weaving_frequency=0.0, weaving_mode=0, weaving_amplitude=0.0, weaving_dwell_time_left=0.0, weaving_dwell_time_right=0.0, p1=xiaoyu_welding_interfaces.msg.WeavingPoint(x=0.0, y=0.0, z=0.0, dwell_time_ratio=0.0), p2=xiaoyu_welding_interfaces.msg.WeavingPoint(x=0.0, y=0.0, z=0.0, dwell_time_ratio=0.0), p3=xiaoyu_welding_interfaces.msg.WeavingPoint(x=0.0, y=0.0, z=0.0, dwell_time_ratio=0.0), p4=xiaoyu_welding_interfaces.msg.WeavingPoint(x=0.0, y=0.0, z=0.0, dwell_time_ratio=0.0), pn=[]), tcp_extension=0.015, tcp_offset_pitch=0.0, tcp_offset_yaw=0.0, trapezoid_start=0.0, trapezoid_end=0.0)"
            ]
        },
        {
            "type": "geometry_msgs/Point",
            "fieldnames": [
                "_x",
                "_y",
                "_z"
            ],
            "fieldtypes": [
                "double",
                "double",
                "double"
            ],
            "fieldarraylen": [
                -1,
                -1,
                -1
            ],
            "examples": [
                "0.0",
                "0.0",
                "0.0"
            ],
            "constnames": [
                "SLOT_TYPES",
                "x",
                "y",
                "z"
            ],
            "constvalues": [
                "(<rosidl_parser.definition.BasicType object at 0xffff6de54820>, <rosidl_parser.definition.BasicType object at 0xffff6de54850>, <rosidl_parser.definition.BasicType object at 0xffff6de54880>)",
                "0.0",
                "0.0",
                "0.0"
            ]
        },
        {
            "type": "xiaoyu_welding_interfaces/WeldingConfig",
            "fieldnames": [
                "_welding_speed",
                "_welder_control_config",
                "_seam_offsets",
                "_weaving_params",
                "_tcp_extension",
                "_tcp_offset_pitch",
                "_tcp_offset_yaw",
                "_trapezoid_start",
                "_trapezoid_end"
            ],
            "fieldtypes": [
                "float",
                "xiaoyu_welder_msgs/WelderControlConfig",
                "xiaoyu_welding_interfaces/SeamOffsets",
                "xiaoyu_welding_interfaces/WeavingParams",
                "float",
                "float",
                "float",
                "float",
                "float"
            ],
            "fieldarraylen": [
                -1,
                -1,
                -1,
                -1,
                -1,
                -1,
                -1,
                -1,
                -1
            ],
            "examples": [
                "0.0",
                "{}",
                "{}",
                "{}",
                "0.015",
                "0.0",
                "0.0",
                "0.0",
                "0.0"
            ],
            "constnames": [
                "SLOT_TYPES",
                "TCP_EXTENSION__DEFAULT",
                "TCP_OFFSET_PITCH__DEFAULT",
                "TCP_OFFSET_YAW__DEFAULT",
                "TRAPEZOID_END__DEFAULT",
                "TRAPEZOID_START__DEFAULT",
                "seam_offsets",
                "tcp_extension",
                "tcp_offset_pitch",
                "tcp_offset_yaw",
                "trapezoid_end",
                "trapezoid_start",
                "weaving_params",
                "welder_control_config",
                "welding_speed"
            ],
            "constvalues": [
                "(<rosidl_parser.definition.BasicType object at 0xffff6c226410>, <rosidl_parser.definition.NamespacedType object at 0xffff6c226440>, <rosidl_parser.definition.NamespacedType object at 0xffff6c226470>, <rosidl_parser.definition.NamespacedType object at 0xffff6c2264a0>, <rosidl_parser.definition.BasicType object at 0xffff6c2264d0>, <rosidl_parser.definition.BasicType object at 0xffff6c226500>, <rosidl_parser.definition.BasicType object at 0xffff6c226530>, <rosidl_parser.definition.BasicType object at 0xffff6c226560>, <rosidl_parser.definition.BasicType object at 0xffff6c226590>)",
                "0.015",
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "xiaoyu_welding_interfaces.msg.SeamOffsets(seam_start_extend_x=0.0, seam_end_extend_x=0.0, seam_offset_y=0.0, seam_offset_z=0.0, welding_start_point_offset_x=0.0, welding_start_point_offset_y=0.0, welding_start_point_offset_z=0.0)",
                "0.015",
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "xiaoyu_welding_interfaces.msg.WeavingParams(weaving_frequency=0.0, weaving_mode=0, weaving_amplitude=0.0, weaving_dwell_time_left=0.0, weaving_dwell_time_right=0.0, p1=xiaoyu_welding_interfaces.msg.WeavingPoint(x=0.0, y=0.0, z=0.0, dwell_time_ratio=0.0), p2=xiaoyu_welding_interfaces.msg.WeavingPoint(x=0.0, y=0.0, z=0.0, dwell_time_ratio=0.0), p3=xiaoyu_welding_interfaces.msg.WeavingPoint(x=0.0, y=0.0, z=0.0, dwell_time_ratio=0.0), p4=xiaoyu_welding_interfaces.msg.WeavingPoint(x=0.0, y=0.0, z=0.0, dwell_time_ratio=0.0), pn=[])",
                "xiaoyu_welder_msgs.msg.WelderControlConfig(weld_program_number=8, unified_welding_voltage=False, current=0.0, voltage=0.0, voltage_ratio=1.0, close_arc_wait_duration=0.0)",
                "0.0"
            ]
        },
        {
            "type": "xiaoyu_welder_msgs/WelderControlConfig",
            "fieldnames": [
                "_weld_program_number",
                "_unified_welding_voltage",
                "_current",
                "_voltage",
                "_voltage_ratio",
                "_close_arc_wait_duration"
            ],
            "fieldtypes": [
                "int32",
                "boolean",
                "float",
                "float",
                "float",
                "float"
            ],
            "fieldarraylen": [
                -1,
                -1,
                -1,
                -1,
                -1,
                -1
            ],
            "examples": [
                "8",
                "False",
                "0.0",
                "0.0",
                "1.0",
                "0.0"
            ],
            "constnames": [
                "CLOSE_ARC_WAIT_DURATION__DEFAULT",
                "SLOT_TYPES",
                "UNIFIED_WELDING_VOLTAGE__DEFAULT",
                "VOLTAGE_RATIO__DEFAULT",
                "WELD_PROGRAM_NUMBER__DEFAULT",
                "close_arc_wait_duration",
                "current",
                "unified_welding_voltage",
                "voltage",
                "voltage_ratio",
                "weld_program_number"
            ],
            "constvalues": [
                "0.0",
                "(<rosidl_parser.definition.BasicType object at 0xffff6deaace0>, <rosidl_parser.definition.BasicType object at 0xffff6deaad10>, <rosidl_parser.definition.BasicType object at 0xffff6deaad40>, <rosidl_parser.definition.BasicType object at 0xffff6deaad70>, <rosidl_parser.definition.BasicType object at 0xffff6deaada0>, <rosidl_parser.definition.BasicType object at 0xffff6deaadd0>)",
                "False",
                "1.0",
                "8",
                "0.0",
                "0.0",
                "False",
                "0.0",
                "1.0",
                "8"
            ]
        },
        {
            "type": "xiaoyu_welding_interfaces/SeamOffsets",
            "fieldnames": [
                "_seam_start_extend_x",
                "_seam_end_extend_x",
                "_seam_offset_y",
                "_seam_offset_z",
                "_welding_start_point_offset_x",
                "_welding_start_point_offset_y",
                "_welding_start_point_offset_z"
            ],
            "fieldtypes": [
                "float",
                "float",
                "float",
                "float",
                "float",
                "float",
                "float"
            ],
            "fieldarraylen": [
                -1,
                -1,
                -1,
                -1,
                -1,
                -1,
                -1
            ],
            "examples": [
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "0.0"
            ],
            "constnames": [
                "SEAM_END_EXTEND_X__DEFAULT",
                "SEAM_OFFSET_Y__DEFAULT",
                "SEAM_OFFSET_Z__DEFAULT",
                "SEAM_START_EXTEND_X__DEFAULT",
                "SLOT_TYPES",
                "WELDING_START_POINT_OFFSET_X__DEFAULT",
                "WELDING_START_POINT_OFFSET_Y__DEFAULT",
                "WELDING_START_POINT_OFFSET_Z__DEFAULT",
                "seam_end_extend_x",
                "seam_offset_y",
                "seam_offset_z",
                "seam_start_extend_x",
                "welding_start_point_offset_x",
                "welding_start_point_offset_y",
                "welding_start_point_offset_z"
            ],
            "constvalues": [
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "(<rosidl_parser.definition.BasicType object at 0xffff6c2242b0>, <rosidl_parser.definition.BasicType object at 0xffff6c2242e0>, <rosidl_parser.definition.BasicType object at 0xffff6c224310>, <rosidl_parser.definition.BasicType object at 0xffff6c224340>, <rosidl_parser.definition.BasicType object at 0xffff6c224370>, <rosidl_parser.definition.BasicType object at 0xffff6c2243a0>, <rosidl_parser.definition.BasicType object at 0xffff6c2243d0>)",
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "0.0"
            ]
        },
        {
            "type": "xiaoyu_welding_interfaces/WeavingParams",
            "fieldnames": [
                "_weaving_frequency",
                "_weaving_mode",
                "_weaving_amplitude",
                "_weaving_dwell_time_left",
                "_weaving_dwell_time_right",
                "_p1",
                "_p2",
                "_p3",
                "_p4",
                "_pn"
            ],
            "fieldtypes": [
                "float",
                "int32",
                "float",
                "float",
                "float",
                "xiaoyu_welding_interfaces/WeavingPoint",
                "xiaoyu_welding_interfaces/WeavingPoint",
                "xiaoyu_welding_interfaces/WeavingPoint",
                "xiaoyu_welding_interfaces/WeavingPoint",
                "xiaoyu_welding_interfaces/WeavingPoint"
            ],
            "fieldarraylen": [
                -1,
                -1,
                -1,
                -1,
                -1,
                -1,
                -1,
                -1,
                -1,
                0
            ],
            "examples": [
                "0.0",
                "0",
                "0.0",
                "0.0",
                "0.0",
                "{}",
                "{}",
                "{}",
                "{}",
                "[]"
            ],
            "constnames": [
                "MODE_FOUR_POINTS",
                "MODE_MULTI_POINTS",
                "MODE_NO_WEAVING",
                "MODE_THREE_POINTS",
                "MODE_TWO_POINTS",
                "SLOT_TYPES",
                "WEAVING_AMPLITUDE__DEFAULT",
                "WEAVING_DWELL_TIME_LEFT__DEFAULT",
                "WEAVING_DWELL_TIME_RIGHT__DEFAULT",
                "WEAVING_FREQUENCY__DEFAULT",
                "WEAVING_MODE__DEFAULT",
                "p1",
                "p2",
                "p3",
                "p4",
                "pn",
                "weaving_amplitude",
                "weaving_dwell_time_left",
                "weaving_dwell_time_right",
                "weaving_frequency",
                "weaving_mode"
            ],
            "constvalues": [
                "3",
                "4",
                "0",
                "2",
                "1",
                "(<rosidl_parser.definition.BasicType object at 0xffff6c225330>, <rosidl_parser.definition.BasicType object at 0xffff6c225360>, <rosidl_parser.definition.BasicType object at 0xffff6c225390>, <rosidl_parser.definition.BasicType object at 0xffff6c2253c0>, <rosidl_parser.definition.BasicType object at 0xffff6c2253f0>, <rosidl_parser.definition.NamespacedType object at 0xffff6c225420>, <rosidl_parser.definition.NamespacedType object at 0xffff6c225450>, <rosidl_parser.definition.NamespacedType object at 0xffff6c225480>, <rosidl_parser.definition.NamespacedType object at 0xffff6c2254b0>, <rosidl_parser.definition.UnboundedSequence object at 0xffff6c225510>)",
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "0",
                "xiaoyu_welding_interfaces.msg.WeavingPoint(x=0.0, y=0.0, z=0.0, dwell_time_ratio=0.0)",
                "xiaoyu_welding_interfaces.msg.WeavingPoint(x=0.0, y=0.0, z=0.0, dwell_time_ratio=0.0)",
                "xiaoyu_welding_interfaces.msg.WeavingPoint(x=0.0, y=0.0, z=0.0, dwell_time_ratio=0.0)",
                "xiaoyu_welding_interfaces.msg.WeavingPoint(x=0.0, y=0.0, z=0.0, dwell_time_ratio=0.0)",
                "[]",
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "0"
            ]
        },
        {
            "type": "xiaoyu_welding_interfaces/WeavingPoint",
            "fieldnames": [
                "_x",
                "_y",
                "_z",
                "_dwell_time_ratio"
            ],
            "fieldtypes": [
                "float",
                "float",
                "float",
                "float"
            ],
            "fieldarraylen": [
                -1,
                -1,
                -1,
                -1
            ],
            "examples": [
                "0.0",
                "0.0",
                "0.0",
                "0.0"
            ],
            "constnames": [
                "DWELL_TIME_RATIO__DEFAULT",
                "SLOT_TYPES",
                "X__DEFAULT",
                "Y__DEFAULT",
                "Z__DEFAULT",
                "dwell_time_ratio",
                "x",
                "y",
                "z"
            ],
            "constvalues": [
                "0.0",
                "(<rosidl_parser.definition.BasicType object at 0xffff6c225b10>, <rosidl_parser.definition.BasicType object at 0xffff6c225b40>, <rosidl_parser.definition.BasicType object at 0xffff6c225b70>, <rosidl_parser.definition.BasicType object at 0xffff6c225ba0>)",
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "0.0",
                "0.0"
            ]
        }
    ]
}