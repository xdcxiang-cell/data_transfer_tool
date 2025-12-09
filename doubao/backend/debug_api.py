import requests
import json

BASE_URL = "http://localhost:8100/api"

# 测试创建数据源
print("测试创建数据源API:")
source_data = {
    "name": "SQLite源数据库",
    "type": "sqlite",
    "database": "source_db.db",
    "description": "测试源数据库"
}
response = requests.post(f"{BASE_URL}/datasources", json=source_data)
print(f"状态码: {response.status_code}")
print(f"返回内容: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")