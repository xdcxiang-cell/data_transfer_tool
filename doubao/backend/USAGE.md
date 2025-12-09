# 数据迁移工具后端服务使用指南

## 环境准备

### 1. 创建虚拟环境
```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
# macOS/Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 2. 安装依赖
```bash
pip install -r requirements.txt
```

## 启动服务

### 方式一：直接运行
```bash
python main.py
```

### 方式二：使用uvicorn启动
```bash
uvicorn main:app --host 0.0.0.0 --port 8100 --reload
```

服务启动后，可以通过以下地址访问：
- API文档: http://localhost:8100/docs
- Redoc文档: http://localhost:8100/redoc

## API接口说明

### 数据源管理

1. **创建数据源**
```
POST /api/data_sources/
```
请求体示例：
```json
{
    "name": "测试MySQL数据源",
    "type": "mysql",
    "host": "localhost",
    "port": 3306,
    "database": "test_db",
    "username": "root",
    "password": "123456"
}
```

2. **获取数据源列表**
```
GET /api/data_sources/?skip=0&limit=10
```

3. **获取单个数据源信息**
```
GET /api/data_sources/{source_id}
```

4. **更新数据源**
```
PUT /api/data_sources/{source_id}
```

5. **删除数据源**
```
DELETE /api/data_sources/{source_id}
```

### 迁移任务管理

1. **创建迁移任务**
```
POST /api/migration_tasks/
```
请求体示例：
```json
{
    "name": "测试迁移任务",
    "source_id": 1,
    "target_id": 2,
    "table_names": "users,orders,products",
    "migrate_structure": true,
    "migrate_records": true
}
```

2. **获取迁移任务列表**
```
GET /api/migration_tasks/?skip=0&limit=10
```

3. **获取单个迁移任务信息**
```
GET /api/migration_tasks/{task_id}
```

4. **更新迁移任务**
```
PUT /api/migration_tasks/{task_id}
```

5. **删除迁移任务**
```
DELETE /api/migration_tasks/{task_id}
```

6. **启动迁移任务**
```
POST /api/migration_tasks/{task_id}/start
```

7. **停止迁移任务**
```
POST /api/migration_tasks/{task_id}/stop
```

### 数据库连接测试

```
POST /api/test_connection
```
请求体示例：
```json
{
    "type": "mysql",
    "host": "localhost",
    "port": 3306,
    "database": "test_db",
    "username": "root",
    "password": "123456"
}
```

## 支持的数据库类型

- MySQL
- SQL Server

## 注意事项

1. SQL Server连接需要安装ODBC Driver 18 for SQL Server
2. 数据迁移会在后台异步执行，可以通过查询任务接口获取迁移进度
3. 默认使用SQLite存储数据源和任务信息，生产环境建议使用MySQL或PostgreSQL
4. 迁移大表时建议使用分批迁移，默认批处理大小为1000条记录
