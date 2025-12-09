import requests
import json
import time

# API基础地址
BASE_URL = "http://localhost:8100/api"

def test_sqlite_migration():
    print("=== SQLite数据库迁移测试 ===\n")
    
    try:
        # 1. 创建源数据源
        print("1. 创建源数据源 (source_db.db)")
        source_data = {
            "name": "SQLite源数据库",
            "type": "sqlite",
            "database": "source_db.db",
            "description": "测试源数据库"
        }
        try:
            response = requests.post(f"{BASE_URL}/data_sources/", json=source_data)
            print(f"   响应状态码: {response.status_code}")
            source_ds = response.json()
            print(f"   响应内容: {source_ds}")
            print(f"   源数据源创建成功，ID: {source_ds['id']}")
        except Exception as e:
            print(f"   创建失败: {str(e)}")
            raise
        
        # 2. 创建目标数据源
        print("\n2. 创建目标数据源 (target_db.db)")
        target_data = {
            "name": "SQLite目标数据库",
            "type": "sqlite", 
            "database": "target_db.db",
            "description": "测试目标数据库"
        }
        response = requests.post(f"{BASE_URL}/data_sources/", json=target_data)
        target_ds = response.json()
        print(f"   目标数据源创建成功，ID: {target_ds['id']}")
        
        # 3. 测试数据库连接
        print("\n3. 测试源数据库连接")
        test_data = {
            "type": "sqlite",
            "database": "source_db.db"
        }
        response = requests.post(f"{BASE_URL}/test_connection", json=test_data)
        result = response.json()
        print(f"   源数据库连接测试: {'成功' if result['success'] else '失败'} - {result['message']}")
        
        print("\n4. 测试目标数据库连接")
        test_data = {
            "type": "sqlite",
            "database": "target_db.db"
        }
        response = requests.post(f"{BASE_URL}/test_connection", json=test_data)
        result = response.json()
        print(f"   目标数据库连接测试: {'成功' if result['success'] else '失败'} - {result['message']}")
        
        # 4. 创建迁移任务
        print("\n5. 创建迁移任务")
        task_data = {
            "name": "SQLite测试迁移任务",
            "source_id": source_ds['id'],
            "target_id": target_ds['id'],
            "tables": ["users", "products"],
            "description": "测试SQLite数据库之间的数据迁移"
        }
        response = requests.post(f"{BASE_URL}/migration_tasks/", json=task_data)
        migration_task = response.json()
        print(f"   迁移任务创建成功，ID: {migration_task['id']}")
        
        # 5. 启动迁移任务
        print("\n6. 启动迁移任务")
        response = requests.post(f"{BASE_URL}/migration_tasks/{migration_task['id']}/start")
        start_result = response.json()
        print(f"   迁移任务启动结果: {start_result['message']}")
        
        # 6. 等待迁移完成
        print("\n7. 等待迁移完成...")
        time.sleep(3)
        
        # 7. 检查任务状态
        print("\n8. 检查迁移任务状态")
        response = requests.get(f"{BASE_URL}/migration_tasks/{migration_task['id']}")
        task_status = response.json()
        print(f"   任务状态: {task_status['status']}")
        print(f"   创建时间: {task_status['create_time']}")
        print(f"   更新时间: {task_status['update_time']}")
        print(f"   迁移日志: {task_status['log']}")
        
        # 8. 验证迁移结果
        print("\n9. 验证迁移结果")
        import sqlite3
        
        # 源数据库查询
        source_conn = sqlite3.connect('source_db.db')
        source_cursor = source_conn.cursor()
        source_cursor.execute("SELECT COUNT(*) FROM users")
        source_users = source_cursor.fetchone()[0]
        source_cursor.execute("SELECT COUNT(*) FROM products")
        source_products = source_cursor.fetchone()[0]
        source_conn.close()
        
        # 目标数据库查询
        target_conn = sqlite3.connect('target_db.db')
        target_cursor = target_conn.cursor()
        target_cursor.execute("SELECT COUNT(*) FROM users")
        target_users = target_cursor.fetchone()[0]
        target_cursor.execute("SELECT COUNT(*) FROM products")
        target_products = target_cursor.fetchone()[0]
        target_conn.close()
        
        print(f"   源数据库 users 表行数: {source_users}")
        print(f"   目标数据库 users 表行数: {target_users}")
        print(f"   源数据库 products 表行数: {source_products}")
        print(f"   目标数据库 products 表行数: {target_products}")
        
        if source_users == target_users and source_products == target_products:
            print("\n✅ 迁移测试成功！数据完整迁移到目标数据库。")
        else:
            print("\n❌ 迁移测试失败！数据迁移不完整。")
            
    except Exception as e:
        print(f"\n❌ 测试过程中出现错误: {str(e)}")

if __name__ == "__main__":
    test_sqlite_migration()