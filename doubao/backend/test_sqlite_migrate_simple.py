import requests
import json
import time
import sqlite3
import os

# 先重置目标数据库
if os.path.exists('target_db.db'):
    os.remove('target_db.db')
sqlite3.connect('target_db.db').close()

# API基础地址
BASE_URL = "http://localhost:8100/api"

def main():
    print("=== SQLite数据库迁移测试 ===\n")
    
    # 1. 测试数据库连接
    print("1. 测试源数据库连接")
    test_data = {
        "type": "sqlite",
        "database": "source_db.db"
    }
    response = requests.post(f"{BASE_URL}/test_connection", json=test_data)
    result = response.json()
    print(f"   源数据库连接测试: {'成功' if result['success'] else '失败'} - {result['message']}")
    
    # 2. 直接测试数据迁移
    print("\n2. 直接测试数据迁移")
    
    from data_migrate import DataMigrator
    
    source_config = {
        "type": "sqlite",
        "database": "source_db.db"
    }
    
    target_config = {
        "type": "sqlite",
        "database": "target_db.db"
    }
    
    try:
        migrator = DataMigrator()
        migrator.connect(source_config, target_config)
        
        print("\n3. 迁移表结构和数据...")
        tables = ['users', 'products']
        
        print("   迁移表结构...")
        created_tables, skipped_tables = migrator.migrate_table_structure(tables)
        for msg in created_tables:
            print(f"     {msg}")
        for msg in skipped_tables:
            print(f"     {msg}")
        
        print("\n   迁移表数据...")
        migrated_count, failed_tables = migrator.migrate_table_data(tables)
        for table, count in migrated_count.items():
            print(f"     {table} 表: {count} 条数据迁移完成")
        for msg in failed_tables:
            print(f"     {msg}")
        
        print("\n4. 迁移完成！")
        
        # 5. 验证迁移结果
        print("\n5. 验证迁移结果")
        
        # 源数据库查询
        source_conn = sqlite3.connect('source_db.db')
        source_cursor = source_conn.cursor()
        source_cursor.execute("SELECT COUNT(*) FROM users")
        source_users = source_cursor.fetchone()[0]
        source_cursor.execute("SELECT * FROM users LIMIT 1")
        source_user_sample = source_cursor.fetchone()
        
        source_cursor.execute("SELECT COUNT(*) FROM products")
        source_products = source_cursor.fetchone()[0]
        source_cursor.execute("SELECT * FROM products LIMIT 1")
        source_product_sample = source_cursor.fetchone()
        source_conn.close()
        
        # 目标数据库查询
        target_conn = sqlite3.connect('target_db.db')
        target_cursor = target_conn.cursor()
        
        try:
            target_cursor.execute("SELECT COUNT(*) FROM users")
            target_users = target_cursor.fetchone()[0]
            target_cursor.execute("SELECT * FROM users LIMIT 1")
            target_user_sample = target_cursor.fetchone()
            
            target_cursor.execute("SELECT COUNT(*) FROM products")
            target_products = target_cursor.fetchone()[0]
            target_cursor.execute("SELECT * FROM products LIMIT 1")
            target_product_sample = target_cursor.fetchone()
            
            print(f"   源数据库 users 表行数: {source_users}")
            print(f"   目标数据库 users 表行数: {target_users}")
            print(f"   源数据库第一条用户数据: {source_user_sample}")
            print(f"   目标数据库第一条用户数据: {target_user_sample}")
            print(f"\n   源数据库 products 表行数: {source_products}")
            print(f"   目标数据库 products 表行数: {target_products}")
            print(f"   源数据库第一条产品数据: {source_product_sample}")
            print(f"   目标数据库第一条产品数据: {target_product_sample}")
            
            if source_users == target_users and source_products == target_products:
                print("\n✅ 迁移测试成功！数据完整迁移到目标数据库。")
            else:
                print("\n❌ 迁移测试失败！数据迁移不完整。")
                
        except Exception as e:
            print(f"\n❌ 查询目标数据库失败: {str(e)}")
        finally:
            target_conn.close()
            
    except Exception as e:
        print(f"\n❌ 迁移过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()