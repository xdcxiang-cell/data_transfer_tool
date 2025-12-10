from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
import os
import pyodbc
import mysql.connector
from mysql.connector import Error

app = FastAPI(title="数据迁移工具后端服务")

# 配置CORS中间件
origins = [
    "http://localhost:5173",  # 前端开发服务器地址
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 数据库配置 - 使用SQLite作为示例，实际使用时可配置为MySQL或SQL Server
SQLALCHEMY_DATABASE_URL = "sqlite:///./data_transfer.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# 数据库模型定义
class DataSource(Base):
    __tablename__ = "data_sources"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), index=True, unique=True, nullable=False)
    type = Column(String(20), nullable=False)  # "mysql" 或 "sqlserver"
    host = Column(String(100), nullable=False)
    port = Column(Integer, nullable=False)
    database = Column(String(100), nullable=False)
    username = Column(String(100), nullable=False)
    password = Column(String(100), nullable=False)
    create_time = Column(DateTime, default=datetime.utcnow)
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class MigrationTask(Base):
    __tablename__ = "migration_tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), index=True, unique=True, nullable=False)
    source_id = Column(Integer, nullable=False)
    target_id = Column(Integer, nullable=False)
    table_names = Column(Text)  # 逗号分隔的表名集合，如"table1,table2,table3"
    migrate_structure = Column(Boolean, default=True)  # 是否进行数据库结构迁移
    migrate_records = Column(Boolean, default=True)  # 是否进行数据库记录迁移
    status = Column(String(20), default="pending")  # "pending", "running", "completed", "failed"
    progress = Column(Integer, default=0)
    create_time = Column(DateTime, default=datetime.utcnow)
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    log = Column(Text)

# 创建数据库表
Base.metadata.create_all(bind=engine)

# Pydantic模型定义
class ConnectionTestRequest(BaseModel):
    type: str
    host: str
    port: int
    database: str
    username: str
    password: str

class DataSourceCreate(BaseModel):
    name: str
    type: str
    host: str
    port: int
    database: str
    username: str
    password: str

class DataSourceUpdate(BaseModel):
    name: str | None = None
    type: str | None = None
    host: str | None = None
    port: int | None = None
    database: str | None = None
    username: str | None = None
    password: str | None = None

class MigrationTaskCreate(BaseModel):
    name: str
    source_id: int
    target_id: int
    table_names: str | None = None
    migrate_structure: bool = True
    migrate_records: bool = True

class MigrationTaskUpdate(BaseModel):
    name: str | None = None
    source_id: int | None = None
    target_id: int | None = None
    table_names: str | None = None
    migrate_structure: bool | None = None
    migrate_records: bool | None = None
    status: str | None = None
    progress: int | None = None
    log: str | None = None

# 依赖函数：获取数据库会话
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# 数据源管理API
@app.post("/api/data_sources/", response_model=dict)
def create_data_source(source: DataSourceCreate, db: Session = Depends(get_db)):
    # 检查数据源类型是否合法
    if source.type not in ["mysql", "sqlserver"]:
        raise HTTPException(status_code=400, detail="不支持的数据库类型，仅支持mysql和sqlserver")
    
    # 检查数据源名称是否已存在
    if db.query(DataSource).filter(DataSource.name == source.name).first():
        raise HTTPException(status_code=400, detail="数据源名称已存在")
    
    db_source = DataSource(**source.dict())
    db.add(db_source)
    db.commit()
    db.refresh(db_source)
    return {"id": db_source.id, "name": db_source.name, "message": "数据源创建成功"}

@app.get("/api/data_sources/", response_model=list[dict])
def get_data_sources(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    sources = db.query(DataSource).offset(skip).limit(limit).all()
    return [{"id": s.id, "name": s.name, "type": s.type, "host": s.host, "port": s.port, "database": s.database, "create_time": s.create_time} for s in sources]

@app.get("/api/data_sources/{source_id}", response_model=dict)
def get_data_source(source_id: int, db: Session = Depends(get_db)):
    source = db.query(DataSource).filter(DataSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="数据源不存在")
    return {"id": source.id, "name": source.name, "type": source.type, "host": source.host, "port": source.port, "database": source.database, "username": source.username, "create_time": source.create_time}

@app.put("/api/data_sources/{source_id}", response_model=dict)
def update_data_source(source_id: int, source: DataSourceUpdate, db: Session = Depends(get_db)):
    db_source = db.query(DataSource).filter(DataSource.id == source_id).first()
    if not db_source:
        raise HTTPException(status_code=404, detail="数据源不存在")
    
    # 检查新名称是否已存在（如果更新了名称）
    if source.name and source.name != db_source.name:
        if db.query(DataSource).filter(DataSource.name == source.name).first():
            raise HTTPException(status_code=400, detail="数据源名称已存在")
    
    # 更新字段
    update_data = source.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_source, key, value)
    
    db.commit()
    db.refresh(db_source)
    return {"id": db_source.id, "name": db_source.name, "message": "数据源更新成功"}

@app.delete("/api/data_sources/{source_id}", response_model=dict)
def delete_data_source(source_id: int, db: Session = Depends(get_db)):
    source = db.query(DataSource).filter(DataSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="数据源不存在")
    
    db.delete(source)
    db.commit()
    return {"id": source_id, "message": "数据源删除成功"}

# 数据库连接测试API
def test_connection(db_type: str, host: str, port: int, database: str, username: str, password: str):
    """
    测试数据库连接
    """
    try:
        if db_type == "mysql":
            connection = mysql.connector.connect(
                host=host,
                port=port,
                database=database,
                user=username,
                password=password
            )
            if connection.is_connected():
                connection.close()
                return True, "MySQL数据库连接成功"
        elif db_type == "sqlserver":
            connection_string = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={host},{port};DATABASE={database};UID={username};PWD={password}'
            connection = pyodbc.connect(connection_string)
            connection.close()
            return True, "SQL Server数据库连接成功"
        else:
            return False, f"不支持的数据库类型: {db_type}"
    except Error as e:
        return False, f"MySQL连接失败: {str(e)}"
    except pyodbc.Error as e:
        return False, f"SQL Server连接失败: {str(e)}"
    except Exception as e:
        return False, f"连接失败: {str(e)}"

# 数据迁移工具类
class DataMigrator:
    def __init__(self, source_config, target_config):
        self.source_config = source_config
        self.target_config = target_config
        self.source_conn = None
        self.target_conn = None
        self.source_cursor = None
        self.target_cursor = None
    
    def connect(self):
        """建立源和目标数据库连接"""
        try:
            # 连接源数据库
            if self.source_config["type"] == "mysql":
                self.source_conn = mysql.connector.connect(
                    host=self.source_config["host"],
                    port=self.source_config["port"],
                    database=self.source_config["database"],
                    user=self.source_config["username"],
                    password=self.source_config["password"]
                )
                self.source_cursor = self.source_conn.cursor(dictionary=True)
            elif self.source_config["type"] == "sqlserver":
                source_conn_str = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={self.source_config["host"]},{self.source_config["port"]};DATABASE={self.source_config["database"]};UID={self.source_config["username"]};PWD={self.source_config["password"]}'
                self.source_conn = pyodbc.connect(source_conn_str)
                self.source_cursor = self.source_conn.cursor()
            
            # 连接目标数据库
            if self.target_config["type"] == "mysql":
                self.target_conn = mysql.connector.connect(
                    host=self.target_config["host"],
                    port=self.target_config["port"],
                    database=self.target_config["database"],
                    user=self.target_config["username"],
                    password=self.target_config["password"]
                )
                self.target_cursor = self.target_conn.cursor(dictionary=True)
            elif self.target_config["type"] == "sqlserver":
                target_conn_str = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={self.target_config["host"]},{self.target_config["port"]};DATABASE={self.target_config["database"]};UID={self.target_config["username"]};PWD={self.target_config["password"]}'
                self.target_conn = pyodbc.connect(target_conn_str)
                self.target_cursor = self.target_conn.cursor()
            
            return True, "数据库连接成功"
        except Exception as e:
            return False, f"数据库连接失败: {str(e)}"
    
    def get_tables(self):
        """获取源数据库中的所有表名"""
        try:
            tables = []
            if self.source_config["type"] == "mysql":
                self.source_cursor.execute("SHOW TABLES")
                tables = [table[0] for table in self.source_cursor.fetchall()]
            elif self.source_config["type"] == "sqlserver":
                self.source_cursor.execute("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE'")
                tables = [row.TABLE_NAME for row in self.source_cursor.fetchall()]
            return tables
        except Exception as e:
            raise Exception(f"获取表列表失败: {str(e)}")
    
    def get_table_schema(self, table_name):
        """获取表结构"""
        try:
            if self.source_config["type"] == "mysql":
                self.source_cursor.execute(f"DESCRIBE {table_name}")
                return self.source_cursor.fetchall()
            elif self.source_config["type"] == "sqlserver":
                self.source_cursor.execute(f"SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = '{table_name}' ORDER BY ORDINAL_POSITION")
                return self.source_cursor.fetchall()
        except Exception as e:
            raise Exception(f"获取表结构失败: {str(e)}")
    
    def create_table(self, table_name, schema=None):
        """在目标数据库中创建表"""
        try:
            if not schema:
                schema = self.get_table_schema(table_name)
            
            # 简单的表结构迁移实现，根据不同数据库类型生成建表语句
            if self.target_config["type"] == "mysql":
                create_stmt = f"CREATE TABLE IF NOT EXISTS {table_name} ("
                columns = []
                for col in schema:
                    col_def = f"`{col['Field']}` {col['Type']}"
                    if col.get('Key') == 'PRI':
                        col_def += " PRIMARY KEY"
                        if 'int' in col['Type'] and col.get('Extra') == 'auto_increment':
                            col_def += " AUTO_INCREMENT"
                    if col.get('Null') == 'NO':
                        col_def += " NOT NULL"
                    if col.get('Default') is not None:
                        # 对于timestamp和datetime类型的默认值，不需要添加单引号
                        if ('datetime' in col['Type'] or 'timestamp' in col['Type']) and col['Default'] in ('CURRENT_TIMESTAMP', 'now()'):
                            col_def += f" DEFAULT {col['Default']}"
                        else:
                            col_def += f" DEFAULT '{col['Default']}'"
                    columns.append(col_def)
                create_stmt += ", ".join(columns) + ")"
                self.target_cursor.execute(create_stmt)
            elif self.target_config["type"] == "sqlserver":
                create_stmt = f"IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='{table_name}' AND xtype='U') CREATE TABLE {table_name} ("
                columns = []
                for col in schema:
                    col_def = f"[{col.COLUMN_NAME}] {col.DATA_TYPE}"
                    if col.CHARACTER_MAXIMUM_LENGTH is not None:
                        col_def += f"({col.CHARACTER_MAXIMUM_LENGTH})"
                    if col.IS_NULLABLE == "NO":
                        col_def += " NOT NULL"
                    columns.append(col_def)
                create_stmt += ", ".join(columns) + ")"
                self.target_cursor.execute(create_stmt)
            
            self.target_conn.commit()
            return True, f"表 {table_name} 创建成功"
        except Exception as e:
            self.target_conn.rollback()
            return False, f"表 {table_name} 创建失败: {str(e)}"
    
    def migrate_records(self, table_name, batch_size=1000):
        """迁移表数据"""
        try:
            # 获取总记录数
            self.source_cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            total_count = self.source_cursor.fetchone()
            total = total_count[0] if isinstance(total_count, (tuple, list)) else total_count["COUNT(*)"]
            
            migrated = 0
            offset = 0
            
            while offset < total:
                # 分批读取数据
                if self.source_config["type"] == "mysql":
                    self.source_cursor.execute(f"SELECT * FROM {table_name} LIMIT {batch_size} OFFSET {offset}")
                elif self.source_config["type"] == "sqlserver":
                    self.source_cursor.execute(f"SELECT * FROM (SELECT *, ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) AS row_num FROM {table_name}) AS sub WHERE row_num > {offset} AND row_num <= {offset + batch_size}")
                
                rows = self.source_cursor.fetchall()
                
                if not rows:
                    break
                
                # 插入数据到目标表
                if rows:
                    columns = list(rows[0].keys()) if isinstance(rows[0], dict) else [column[0] for column in self.source_cursor.description]
                    placeholders = ", ".join(["%s"] * len(columns)) if self.target_config["type"] == "mysql" else ", ".join(["?"] * len(columns))
                    insert_stmt = f"INSERT INTO {table_name} ({', '.join(columns)}) VALUES ({placeholders})"
                    
                    data_rows = []
                    for row in rows:
                        if isinstance(row, dict):
                            data_rows.append(tuple(row.values()))
                        else:
                            data_rows.append(tuple(row))
                    
                    if self.target_config["type"] == "mysql":
                        self.target_cursor.executemany(insert_stmt, data_rows)
                    elif self.target_config["type"] == "sqlserver":
                        for data_row in data_rows:
                            self.target_cursor.execute(insert_stmt, data_row)
                    
                    self.target_conn.commit()
                    migrated += len(rows)
                
                offset += batch_size
            
            return True, f"表 {table_name} 数据迁移完成，共迁移 {migrated} 条记录"
        except Exception as e:
            self.target_conn.rollback()
            return False, f"表 {table_name} 数据迁移失败: {str(e)}"
    
    def close_connections(self):
        """关闭数据库连接"""
        if self.source_cursor:
            self.source_cursor.close()
        if self.source_conn:
            self.source_conn.close()
        if self.target_cursor:
            self.target_cursor.close()
        if self.target_conn:
            self.target_conn.close()

@app.post("/api/test_connection", response_model=dict)
def test_database_connection(request: ConnectionTestRequest):
    if request.type not in ["mysql", "sqlserver"]:
        raise HTTPException(status_code=400, detail="不支持的数据库类型，仅支持mysql和sqlserver")
    
    success, message = test_connection(request.type, request.host, request.port, request.database, request.username, request.password)
    return {"success": success, "message": message}

# 数据迁移任务管理API
@app.post("/api/migration_tasks/", response_model=dict)
def create_migration_task(task: MigrationTaskCreate, db: Session = Depends(get_db)):
    # 检查源和目标数据源是否存在
    source = db.query(DataSource).filter(DataSource.id == task.source_id).first()
    target = db.query(DataSource).filter(DataSource.id == task.target_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="源数据源不存在")
    if not target:
        raise HTTPException(status_code=404, detail="目标数据源不存在")
    
    # 检查任务名称是否已存在
    if db.query(MigrationTask).filter(MigrationTask.name == task.name).first():
        raise HTTPException(status_code=400, detail="任务名称已存在")
    
    db_task = MigrationTask(**task.dict())
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return {"id": db_task.id, "name": db_task.name, "message": "迁移任务创建成功"}

@app.get("/api/migration_tasks/", response_model=list[dict])
def get_migration_tasks(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    tasks = db.query(MigrationTask).offset(skip).limit(limit).all()
    return [{"id": t.id, "name": t.name, "source_id": t.source_id, "target_id": t.target_id, "table_names": t.table_names, "migrate_structure": t.migrate_structure, "migrate_records": t.migrate_records, "status": t.status, "progress": t.progress, "create_time": t.create_time} for t in tasks]

@app.get("/api/migration_tasks/{task_id}", response_model=dict)
def get_migration_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(MigrationTask).filter(MigrationTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="迁移任务不存在")
    return {"id": task.id, "name": task.name, "source_id": task.source_id, "target_id": task.target_id, "table_names": task.table_names, "migrate_structure": task.migrate_structure, "migrate_records": task.migrate_records, "status": task.status, "progress": task.progress, "log": task.log, "create_time": task.create_time, "update_time": task.update_time}

@app.put("/api/migration_tasks/{task_id}", response_model=dict)
def update_migration_task(task_id: int, task: MigrationTaskUpdate, db: Session = Depends(get_db)):
    db_task = db.query(MigrationTask).filter(MigrationTask.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="迁移任务不存在")
    
    # 检查新名称是否已存在（如果更新了名称）
    if task.name and task.name != db_task.name:
        if db.query(MigrationTask).filter(MigrationTask.name == task.name).first():
            raise HTTPException(status_code=400, detail="任务名称已存在")
    
    # 检查状态是否合法
    if task.status and task.status not in ["pending", "running", "completed", "failed"]:
        raise HTTPException(status_code=400, detail="不支持的任务状态")
    
    # 更新字段
    update_data = task.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_task, key, value)
    
    db.commit()
    db.refresh(db_task)
    return {"id": db_task.id, "name": db_task.name, "message": "迁移任务更新成功"}

@app.delete("/api/migration_tasks/{task_id}", response_model=dict)
def delete_migration_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(MigrationTask).filter(MigrationTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="迁移任务不存在")
    
    db.delete(task)
    db.commit()
    return {"id": task_id, "message": "迁移任务删除成功"}

@app.post("/api/migration_tasks/{task_id}/start", response_model=dict)
def start_migration_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(MigrationTask).filter(MigrationTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="迁移任务不存在")
    
    if task.status != "pending":
        raise HTTPException(status_code=400, detail="只有待执行状态的任务才能启动")
    
    # 获取源和目标数据源信息
    source = db.query(DataSource).filter(DataSource.id == task.source_id).first()
    target = db.query(DataSource).filter(DataSource.id == task.target_id).first()
    
    if not source:
        raise HTTPException(status_code=404, detail="源数据源不存在")
    if not target:
        raise HTTPException(status_code=404, detail="目标数据源不存在")
    
    # 初始化任务状态
    task.status = "running"
    task.progress = 0
    
    # 构建任务描述
    task_description = "任务已开始执行...\n"
    task_description += f"源数据源: {source.name} ({source.type})\n"
    task_description += f"目标数据源: {target.name} ({target.type})\n"
    if task.table_names:
        task_description += f"迁移表: {task.table_names}\n"
    else:
        task_description += "迁移表: 所有表\n"
    
    if task.migrate_structure:
        task_description += "包含结构迁移\n"
    else:
        task_description += "不包含结构迁移\n"
    
    if task.migrate_records:
        task_description += "包含记录迁移\n"
    else:
        task_description += "不包含记录迁移\n"
    
    task.log = task_description
    db.commit()
    db.refresh(task)
    
    try:
        # 初始化数据迁移工具
        source_config = {
            "type": source.type,
            "host": source.host,
            "port": source.port,
            "database": source.database,
            "username": source.username,
            "password": source.password
        }
        
        target_config = {
            "type": target.type,
            "host": target.host,
            "port": target.port,
            "database": target.database,
            "username": target.username,
            "password": target.password
        }
        
        migrator = DataMigrator(source_config, target_config)
        
        # 建立数据库连接
        conn_success, conn_msg = migrator.connect()
        task.log += f"\n{conn_msg}"
        db.commit()
        db.refresh(task)
        
        if not conn_success:
            task.status = "failed"
            db.commit()
            raise HTTPException(status_code=500, detail=conn_msg)
        
        # 获取需要迁移的表
        tables = []
        if task.table_names:
            tables = [t.strip() for t in task.table_names.split(",")]
        else:
            tables = migrator.get_tables()
            task.table_names = ",".join(tables)
        
        task.log += f"\n共需要迁移 {len(tables)} 个表"
        db.commit()
        db.refresh(task)
        
        # 执行迁移
        success_count = 0
        failed_count = 0
        
        for i, table_name in enumerate(tables):
            try:
                task.log += f"\n\n开始处理表: {table_name}"
                db.commit()
                db.refresh(task)
                
                # 迁移表结构
                if task.migrate_structure:
                    struct_success, struct_msg = migrator.create_table(table_name)
                    task.log += f"\n  结构迁移: {struct_msg}"
                    db.commit()
                    db.refresh(task)
                    if not struct_success:
                        failed_count += 1
                        continue
                
                # 迁移表数据
                if task.migrate_records:
                    data_success, data_msg = migrator.migrate_records(table_name)
                    task.log += f"\n  数据迁移: {data_msg}"
                    db.commit()
                    db.refresh(task)
                    if not data_success:
                        failed_count += 1
                        continue
                
                success_count += 1
            except Exception as e:
                task.log += f"\n  处理失败: {str(e)}"
                db.commit()
                db.refresh(task)
                failed_count += 1
            finally:
                # 更新进度
                task.progress = int((i + 1) / len(tables) * 100)
                db.commit()
                db.refresh(task)
        
        # 完成迁移
        migrator.close_connections()
        
        task.log += f"\n\n迁移完成: {success_count} 个表成功, {failed_count} 个表失败"
        task.status = "completed" if failed_count == 0 else "failed"
        task.progress = 100
        db.commit()
        db.refresh(task)
        
        return {
            "id": task.id, 
            "status": task.status, 
            "progress": task.progress, 
            "log": task.log, 
            "message": f"迁移任务已完成，成功迁移 {success_count} 个表"
        }
        
    except Exception as e:
        task.status = "failed"
        task.log += f"\n\n执行过程中发生错误: {str(e)}"
        db.commit()
        db.refresh(task)
        raise HTTPException(status_code=500, detail=f"迁移失败: {str(e)}")

@app.post("/api/migration_tasks/{task_id}/stop", response_model=dict)
def stop_migration_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(MigrationTask).filter(MigrationTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="迁移任务不存在")
    
    if task.status != "running":
        raise HTTPException(status_code=400, detail="只有运行中的任务才能停止")
    
    task.status = "failed"
    task.log = task.log + "\n任务已被用户停止"
    
    db.commit()
    db.refresh(task)
    return {"id": task.id, "status": task.status, "log": task.log, "message": "迁移任务已停止"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8100)
