# 数据迁移工具后端服务

## 功能特性

1.  **数据源管理**
    - 支持 MySQL 和 SQL Server 数据源
    - 数据源增删改查
    - 数据源连接校验

2.  **迁移任务管理**
    - 创建数据迁移任务
    - 任务状态跟踪
    - 迁移进度监控
    - 迁移日志查看

## 技术栈

- Python 3.8+
- FastAPI
- SQLAlchemy ORM
- PyMySQL (MySQL 驱动)
- pyodbc (SQL Server 驱动)
- SQLite (元数据存储)

## 环境搭建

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

### 3. 运行服务

```bash
python run.py
```

服务将在 http://localhost:8100 启动

API文档地址：http://localhost:8100/docs

## API 接口

### 数据源接口

- `POST /api/data_sources/` - 创建数据源
- `GET /api/data_sources/` - 获取数据源列表
- `GET /api/data_sources/{source_id}` - 获取单个数据源信息
- `PUT /api/data_sources/{source_id}` - 更新数据源
- `DELETE /api/data_sources/{source_id}` - 删除数据源

### 迁移任务接口

- `POST /api/migration_tasks/` - 创建迁移任务
- `GET /api/migration_tasks/` - 获取迁移任务列表
- `GET /api/migration_tasks/{task_id}` - 获取单个迁移任务信息
- `PUT /api/migration_tasks/{task_id}` - 更新迁移任务
- `DELETE /api/migration_tasks/{task_id}` - 删除迁移任务

## 数据库配置

默认使用 SQLite 存储元数据，数据库文件为 `data_transfer.db`。如需使用 MySQL 或 PostgreSQL 存储元数据，请修改 `main.py` 中的 `SQLALCHEMY_DATABASE_URL`：

```python
# MySQL 示例
SQLALCHEMY_DATABASE_URL = "mysql+pymysql://user:password@localhost:3306/data_transfer"

# SQL Server 示例
SQLALCHEMY_DATABASE_URL = "mssql+pyodbc://user:password@localhost:1433/data_transfer?driver=ODBC+Driver+17+for+SQL+Server"
```

## SQL Server 驱动安装

### macOS

```bash
brew install unixodbc
brew install msodbcsql17
```

### Ubuntu/Debian

```bash
sudo apt-get install unixodbc unixodbc-dev
sudo apt-get install msodbcsql17
```

### Windows

从微软官网下载并安装 [ODBC Driver 17 for SQL Server](https://learn.microsoft.com/zh-cn/sql/connect/odbc/download-odbc-driver-for-sql-server?view=sql-server-ver16)