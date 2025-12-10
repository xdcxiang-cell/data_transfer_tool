import requests
import json

# API地址
BASE_URL = "http://localhost:8100/api"

def get_data_sources():
    """获取所有数据源"""
    all_sources = []
    skip = 0
    limit = 100  # 一次获取更多数据
    
    while True:
        url = f"{BASE_URL}/data_sources/?skip={skip}&limit={limit}"
        try:
            response = requests.get(url)
            response.raise_for_status()
            sources = response.json()
            if not sources:
                break
            all_sources.extend(sources)
            skip += limit
        except Exception as e:
            print(f"❌ 获取数据源列表失败: {str(e)}")
            break
    
    return all_sources

def create_data_source(name, db_type, host, port, database, username, password):
    """创建数据源，如果已存在则返回现有数据源"""
    # 先检查是否已存在同名数据源
    data_sources = get_data_sources()
    for ds in data_sources:
        if ds["name"] == name:
            print(f"ℹ️ 数据源 {name} 已存在: {ds}")
            return ds
    
    url = f"{BASE_URL}/data_sources/"
    data = {
        "name": name,
        "type": db_type,
        "host": host,
        "port": port,
        "database": database,
        "username": username,
        "password": password
    }
    
    try:
        response = requests.post(url, json=data)
        response.raise_for_status()
        print(f"✅ 数据源 {name} 创建成功: {response.json()}")
        return response.json()
    except Exception as e:
        print(f"❌ 数据源 {name} 创建失败: {str(e)}")
        return None

def test_connection(data_source):
    """测试数据源连接"""
    url = f"{BASE_URL}/data_sources/test_connection"
    
    try:
        response = requests.post(url, json=data_source)
        response.raise_for_status()
        result = response.json()
        if result["success"]:
            print(f"✅ 数据源连接测试成功: {result['message']}")
        else:
            print(f"❌ 数据源连接测试失败: {result['message']}")
        return result
    except Exception as e:
        print(f"❌ 数据源连接测试失败: {str(e)}")
        return None

def get_migration_tasks():
    """获取所有迁移任务"""
    all_tasks = []
    skip = 0
    limit = 100
    
    while True:
        url = f"{BASE_URL}/migration_tasks/?skip={skip}&limit={limit}"
        try:
            response = requests.get(url)
            response.raise_for_status()
            tasks = response.json()
            if not tasks:
                break
            all_tasks.extend(tasks)
            skip += limit
        except Exception as e:
            print(f"❌ 获取迁移任务列表失败: {str(e)}")
            break
    
    return all_tasks

def create_migration_task(name, source_id, target_id, table_names=None):
    """创建迁移任务，如果已存在则返回现有任务"""
    # 先检查是否已存在同名任务
    tasks = get_migration_tasks()
    for task in tasks:
        if task["name"] == name:
            print(f"ℹ️ 迁移任务 {name} 已存在: {task}")
            return task
    
    url = f"{BASE_URL}/migration_tasks/"
    data = {
        "name": name,
        "source_id": source_id,
        "target_id": target_id,
        "table_names": table_names,
        "migrate_structure": True,
        "migrate_records": True
    }
    
    try:
        response = requests.post(url, json=data)
        response.raise_for_status()
        print(f"✅ 迁移任务 {name} 创建成功: {response.json()}")
        return response.json()
    except Exception as e:
        print(f"❌ 迁移任务 {name} 创建失败: {str(e)}")
        return None

def start_migration_task(task_id):
    """启动迁移任务"""
    url = f"{BASE_URL}/migration_tasks/{task_id}/start"
    
    try:
        response = requests.post(url)
        response.raise_for_status()
        print(f"✅ 迁移任务 {task_id} 启动成功: {response.json()}")
        return response.json()
    except Exception as e:
        print(f"❌ 迁移任务 {task_id} 启动失败: {str(e)}")
        return None

def get_migration_task(task_id):
    """获取迁移任务状态"""
    url = f"{BASE_URL}/migration_tasks/{task_id}"
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        result = response.json()
        print(f"📋 迁移任务 {task_id} 状态: {result['status']}, 进度: {result['progress']}%")
        return result
    except Exception as e:
        print(f"❌ 获取迁移任务状态失败: {str(e)}")
        return None

def verify_migration():
    """验证迁移结果"""
    import mysql.connector
    
    # 连接db2查询数据
    try:
        conn = mysql.connector.connect(
            host="192.168.1.8",
            port=23306,
            user="root",
            password="123456",
            database="db2"
        )
        cursor = conn.cursor()
        
        # 查询users表
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        print(f"\n🧪 验证结果：db2.users 表共有 {user_count} 条记录")
        
        # 查询products表
        cursor.execute("SELECT COUNT(*) FROM products")
        product_count = cursor.fetchone()[0]
        print(f"🧪 验证结果：db2.products 表共有 {product_count} 条记录")
        
        cursor.close()
        conn.close()
        
        return user_count == 3 and product_count == 3
    except Exception as e:
        print(f"❌ 验证迁移结果失败: {str(e)}")
        return False

if __name__ == "__main__":
    print("=== 数据迁移测试 ===\n")
    
    # 测试数据源连接
    print("1. 测试数据源连接...")
    test_source = {
        "name": "test_db1",
        "type": "mysql",
        "host": "192.168.1.8",
        "port": 23306,
        "database": "db1",
        "username": "root",
        "password": "123456"
    }
    test_connection(test_source)
    
    # 创建源数据源
    print("\n2. 创建源数据源 db1...")
    source_db1 = create_data_source(
        name="db1_source",
        db_type="mysql",
        host="192.168.1.8",
        port=23306,
        database="db1",
        username="root",
        password="123456"
    )
    
    # 创建目标数据源
    print("\n3. 创建目标数据源 db2...")
    source_db2 = create_data_source(
        name="db2_target",
        db_type="mysql",
        host="192.168.1.8",
        port=23306,
        database="db2",
        username="root",
        password="123456"
    )
    
    if source_db1 and source_db2:
        # 创建迁移任务
        print("\n4. 创建迁移任务...")
        migration_task = create_migration_task(
            name="db1_to_db2",
            source_id=source_db1["id"],
            target_id=source_db2["id"],
            table_names="users,products"
        )
        
        if migration_task:
            print("\n5. 启动迁移任务...")
            task_id = migration_task["id"]
            try:
                # 先检查任务状态
                task_response = requests.get(f"{BASE_URL}/migration_tasks/{task_id}")
                task_response.raise_for_status()
                task_info = task_response.json()
                
                if task_info['status'] == 'completed':
                    print(f"ℹ️ 迁移任务 {task_id} 已完成，无需重新启动")
                else:
                    start_result = start_migration_task(task_id)
                    print("✅ 迁移任务启动成功")
                print("\n6. 迁移任务启动成功，可以通过API查看任务状态和进度")
                print(f"   GET /api/migration_tasks/{task_id}")
            except requests.exceptions.HTTPError as e:
                print(f"❌ 迁移任务 {task_id} 启动失败: {e}")
            
            print("\n7. 验证迁移结果...")
            # 等待一下让迁移完成
            import time
            time.sleep(2)
            
            # 验证迁移结果
            if verify_migration():
                print("✅ 迁移测试成功！")
            else:
                print("❌ 迁移测试失败！")
