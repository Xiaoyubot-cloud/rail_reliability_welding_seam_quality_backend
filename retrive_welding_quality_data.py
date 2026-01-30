import time
import requests
import json

HOST = "https://gateway.xiaoyubot.com"
Query_Alert_Record = "/api.json?action=xiaoyu-api.operation.alert.queryAlertConfig"
Query_Procedures = "/api.json?action=xiaoyu-api.operation.welding.queryWeldingProcedureGroup"
Query_Robots = "/api.json?action=xiaoyu-api.operation.data.queryRobot"
Query_Config = "/api.json?action=xiaoyu-api.app.queryConfig"
Query_Manual = "/api.json?action=xiaoyu-api.operation.manual.queryManual"
# Query_Manual = "/api.json?action=xiaoyu-api.robot.querySeam"
Query_ConfigV2 = "/api.json?action=xiaoyu-api.operation.manual.getConfigV2"
Query_UserPermission = "/api.json?action=xiaoyu-api.operation.user.queryUserPermission"
Query_Company = "/api.json?action=xiaoyu-api.operation.company.query"
headers = {
    "source": "internal-script",
    "Authorization": "Bearer eyJhbGciOiJIUzUxMiJ9.eyJzdWIiOiJ7XCJjb21wYW55SWRcIjoxLFwiYXBwVHlwZVwiOlwiSU5URVJOQUxfQVBQXCIsXCJ1c2VyVHlwZVwiOlwiZmVpc2h1XCIsXCJ1c2VyUm9sZVwiOlwidXNlclwiLFwidXNlcklkXCI6MjAsXCJ1c2VybmFtZVwiOlwi5ZGo6ZO25bedXCJ9IiwiaWF0IjoxNzY5NDgzMzUxLCJleHAiOjE3NzAwODgxNTF9.cxARBVq7C40hKoGnBeLrsQ144Ry70Nim7iG2JUW1YruOoWA2PZ3uBVwzq6SBxCt2YKSxtwUG6zAwUTpWS8ZThQ"
}

class ProcedureAPIService:
    def __init__(self):
        self.response = None
        self.company_name = None
        self.company_id = None

    def load_cloud_procedures_config_to_local_database(self):
        url = HOST + Query_Manual
        current_timestamp = int(time.time() * 1000)
        query_params = {
            "logId":"36029716-e09a-484f-bc28-95dddc44040e",
            "robotNames":[],
            "startTime":1769097600000,
            "endTime":1769238291088,
            "pageNumber":1,
            "pageSize":10,
            "companyId":0,
            "filterEmptyWeldingImgs":"0",
            "seamQualityEval":"0",
            "evalResult":"0"
        }

        data = {
            "params": json.dumps(query_params, separators=(",", ":")),  # must be JSON string
            "timestamp": current_timestamp,
            "sign": "3c6d322327461cd8101bfca159ca8ed4",
            "x-device-id": "f0f72950-6dcf-4fd5-830a-826d75dd0117",
        }

        try:
            response = requests.post(url, json=data, headers=headers)
            response.raise_for_status()
            resp_json = response.json()
            self.response = resp_json
            return resp_json
        except Exception as e:
            print("❌ Failed to fetch or parse JSON from API:", e)
            return None


if __name__ == "__main__":
    procedureAPIService = ProcedureAPIService()
    procedureAPIService.load_cloud_procedures_config_to_local_database()
    print(procedureAPIService.response)

