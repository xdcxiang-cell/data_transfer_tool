import requests
import time

# API基础地址
BASE_URL = "http://localhost:8100/api"

def test_full_migration_flow():
    print("=== 开始完整数据迁移测试 ===\n")
    
    # 先查询已存在的数据源名称，生成唯一名称
    print("\n0. 查询已存在的数据源")
    try:
        response = requests.get(f"{BASE_URL}/data_sources")
        if response.status_code == 200:
            existing_ds = response.json()
            existing_names = [ds['name'] for ds in existing_ds]
            print(f"✅ 已获取 {len(existing_names)} 个已存在的数据源")
        else:
            existing_names = []
    except Exception as e:
        print(f"⚠️  查询数据源失败，将使用默认名称: {e}")
        existing_names = []

    # 使用手动指定的唯一名称
    source_name = "测试源数据库db1_newest"
    target_name = "测试目标数据库db2_newest"
    migration_name = "测试用户表迁移_newest"
    
    # 1. 测试数据库连接
    print("\n1. 测试源数据库连接 (db1)")
    source_conn_data = {
        "type": "mysql",
        "host": "192.168.1.8",
        "port": 23306,
        "database": "db1",
        "username": "root",
        "password": "123456"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/test_connection", json=source_conn_data)
        if response.status_code == 200:
            print("✅ 源数据库连接成功")
        else:
            print(f"❌ 源数据库连接失败: {response.text}")
            return
    except Exception as e:
        print(f"❌ 请求连接测试API失败: {e}")
        return
    
    print("\n2. 测试目标数据库连接 (db2)")
    target_conn_data = source_conn_data.copy()
    target_conn_data["database"] = "db2"
    
    try:
        response = requests.post(f"{BASE_URL}/test_connection", json=target_conn_data)
        if response.status_code == 200:
            print("✅ 目标数据库连接成功")
        else:
            print(f"❌ 目标数据库连接失败: {response.text}")
            return
    except Exception as e:
        print(f"❌ 请求连接测试API失败: {e}")
        return
    
    # 2. 注册数据源
    print(f"\n3. 注册源数据源 ({source_name})")
    source_data = {
        "name": source_name,
        "type": "mysql",
        "host": "192.168.1.8",
        "port": 23306,
        "database": "db1",
        "username": "root",
        "password": "123456"
    }
    
    response = requests.post(f"{BASE_URL}/data_sources", json=source_data)
    if response.status_code == 200:
        source_ds = response.json()
        print(f"✅ 源数据源注册成功，ID: {source_ds['id']}")
    else:
        print(f"❌ 源数据源注册失败: {response.text}")
        return
    
    print(f"\n4. 注册目标数据源 ({target_name})")
    target_data = source_data.copy()
    target_data["name"] = target_name
    target_data["database"] = "db2"
    
    response = requests.post(f"{BASE_URL}/data_sources", json=target_data)
    if response.status_code == 200:
        target_ds = response.json()
        print(f"✅ 目标数据源注册成功，ID: {target_ds['id']}")
    else:
        print(f"❌ 目标数据源注册失败: {response.text}")
        return
    
    # 3. 创建迁移任务
    print("\n5. 创建数据迁移任务")
    migration_task = {
        "name": "测试用户表迁移",
        "source_datasource_id": source_ds['id'],
        "target_datasource_id": target_ds['id'],
        "tables": ["users"],
        "description": "测试从db1迁移users表到db2"
    }
    
    migration_task = {
        "name": migration_name,
        "source_id": source_ds['id'],
        "target_id": target_ds['id'],
        "table_names": "users",
        "migrate_structure": True,
        "migrate_records": True
    }
    
    response = requests.post(f"{BASE_URL}/migration_tasks", json=migration_task)
    if response.status_code == 200:
        task = response.json()
        print(f"✅ 迁移任务创建成功，ID: {task['id']}")
    else:
        print(f"❌ 迁移任务创建失败: {response.text}")
        return
    
    # 4. 启动迁移任务
    print("\n6. 启动数据迁移任务")
    response = requests.post(f"{BASE_URL}/migration_tasks/{task['id']}/start")
    if response.status_code == 200:
        print("✅ 迁移任务启动成功")
    else:
        print(f"❌ 迁移任务启动失败: {response.text}")
        return
    
    # 5. 等待迁移完成并查询状态
    print("\n7. 等待迁移完成...")
    time.sleep(3)
    
    print("\n8. 查询迁移任务状态")
    response = requests.get(f"{BASE_URL}/migration_tasks/{task['id']}")
    task_status = response.json()
    print(f"任务状态: {task_status['status']}")
    print(f"迁移进度: {task_status['progress']}%")
    print(f"返回数据完整结构: {task_status}")
    if task_status.get('records_migrated'):
        print(f"已迁移记录数: {task_status['records_migrated']}")
    if task_status.get('records_failed'):
        print(f"失败记录数: {task_status['records_failed']}")
    
    if task_status.get('logs'):
        print("\n迁移日志:")
        for log in task_status['logs'][-5:]:  # 显示最后5条日志
            print(f"  - {log}")
    elif task_status.get('log'):
        print(f"\n迁移日志:\n{task_status['log']}")
    
    print("\n=== 迁移测试完成 ===")
    return task_status

if __name__ == "__main__":
    test_full_migration_flow()