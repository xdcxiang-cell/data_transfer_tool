import sqlite3
import os

# 删除已存在的测试数据库
for db_name in ['source_db.db', 'target_db.db']:
    if os.path.exists(db_name):
        os.remove(db_name)

# 创建源数据库和测试表
source_conn = sqlite3.connect('source_db.db')
source_cursor = source_conn.cursor()

# 创建用户表
source_cursor.execute('''
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    age INTEGER,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
''')

# 创建产品表
source_cursor.execute('''
CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    price REAL NOT NULL,
    stock INTEGER DEFAULT 0,
    category TEXT
)
''')

# 插入测试数据
users_data = [
    ('zhangsan', 'zhangsan@example.com', 25),
    ('lisi', 'lisi@example.com', 30),
    ('wangwu', 'wangwu@example.com', 22)
]
source_cursor.executemany('INSERT INTO users (username, email, age) VALUES (?, ?, ?)', users_data)

products_data = [
    ('iPhone 15', 7999, 100, '手机'),
    ('MacBook Pro', 19999, 50, '笔记本电脑'),
    ('AirPods Pro', 1899, 200, '耳机')
]
source_cursor.executemany('INSERT INTO products (name, price, stock, category) VALUES (?, ?, ?, ?)', products_data)

source_conn.commit()
source_conn.close()

# 创建目标数据库（空库）
target_conn = sqlite3.connect('target_db.db')
target_conn.close()

print("测试数据库创建完成:")
print("  source_db.db - 包含users和products表及测试数据")
print("  target_db.db - 空数据库，用于接收迁移数据")