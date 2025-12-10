from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean, text
from sqlalchemy import inspect
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
import os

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
    return {"id": task.id, "name": task.name, "source_id": task.source_id, "target_id": task.target_id, "table_names": task.table_names, "migrate_structure": task.migrate_structure, "migrate_records": task.migrate_records, "status": task.status, "progress": task.progress, "log": task.log, "create_time": task.create_time}

@app.put("/api/migration_tasks/{task_id}", response_model=dict)
def update_migration_task(task_id: int, task: MigrationTaskUpdate, db: Session = Depends(get_db)):
    db_task = db.query(MigrationTask).filter(MigrationTask.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="迁移任务不存在")
    
    # 检查新名称是否已存在（如果更新了名称）
    if task.name and task.name != db_task.name:
        if db.query(MigrationTask).filter(MigrationTask.name == task.name).first():
            raise HTTPException(status_code=400, detail="任务名称已存在")
    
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

# 数据源连接测试接口
@app.post("/api/data_sources/test_connection", response_model=dict)
def test_connection(source: DataSourceCreate):
    try:
        if source.type == "mysql":
            # 创建MySQL连接
            from sqlalchemy import create_engine
            conn_str = f"mysql+pymysql://{source.username}:{source.password}@{source.host}:{source.port}/{source.database}"
            engine = create_engine(conn_str)
            with engine.connect():
                return {"success": True, "message": "MySQL连接测试成功"}
        elif source.type == "sqlserver":
            # 创建SQL Server连接
            from sqlalchemy import create_engine
            conn_str = f"mssql+pyodbc://{source.username}:{source.password}@{source.host}:{source.port}/{source.database}?driver=ODBC+Driver+17+for+SQL+Server"
            engine = create_engine(conn_str)
            with engine.connect():
                return {"success": True, "message": "SQL Server连接测试成功"}
        else:
            raise HTTPException(status_code=400, detail="不支持的数据库类型，仅支持mysql和sqlserver")
    except Exception as e:
        return {"success": False, "message": f"连接测试失败: {str(e)}"}

def get_database_engine(source):
    """根据数据源创建数据库引擎"""
    if source.type == "mysql":
        return create_engine(f"mysql+pymysql://{source.username}:{source.password}@{source.host}:{source.port}/{source.database}")
    elif source.type == "sqlserver":
        return create_engine(f"mssql+pyodbc://{source.username}:{source.password}@{source.host}:{source.port}/{source.database}?driver=ODBC+Driver+17+for+SQL+Server")
    else:
        raise Exception(f"不支持的数据库类型: {source.type}")

def migrate_table_structure(source_engine, target_engine, table_name):
    """迁移表结构"""
    # 获取源表结构
    insp = inspect(source_engine)
    columns = insp.get_columns(table_name)
    
    # 创建建表SQL
    create_sql = f"CREATE TABLE IF NOT EXISTS {table_name} ("
    column_defs = []
    primary_keys = []
    
    for col in columns:
        col_name = col['name']
        col_type = col['type']
        
        # 转换SQL类型
        if hasattr(col_type, 'python_type'):
            if col_type.python_type == int:
                if col.get('autoincrement', False) and col_name == 'id':
                    column_defs.append(f"`{col_name}` INT AUTO_INCREMENT")
                    primary_keys.append(col_name)
                else:
                    column_defs.append(f"`{col_name}` INT")
            elif col_type.python_type == str:
                length = getattr(col_type, 'length', 255)
                column_defs.append(f"`{col_name}` VARCHAR({length})")
            elif col_type.python_type == float:
                column_defs.append(f"`{col_name}` DECIMAL(10,2)")
            elif col_type.python_type == datetime:
                column_defs.append(f"`{col_name}` TIMESTAMP")
            else:
                column_defs.append(f"`{col_name}` {str(col_type)}")
        else:
            column_defs.append(f"`{col_name}` {str(col_type)}")
        
        # 添加非空约束
        if not col.get('nullable', True):
            column_defs[-1] += " NOT NULL"
        
        # 添加默认值
        if col.get('default') is not None:
            if isinstance(col['default'], str):
                # 特殊处理CURRENT_TIMESTAMP，不需要加引号
                if col['default'] == 'CURRENT_TIMESTAMP':
                    column_defs[-1] += f" DEFAULT {col['default']}"
                else:
                    column_defs[-1] += f" DEFAULT '{col['default']}'"
            else:
                column_defs[-1] += f" DEFAULT {col['default']}"
    
    if primary_keys:
        column_defs.append(f"PRIMARY KEY (`{primary_keys[0]}`)")
    
    create_sql += ", ".join(column_defs) + ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;"
    
    # 在目标数据库执行建表SQL
    with target_engine.connect() as conn:
        conn.execute(text(create_sql))
        conn.commit()

def migrate_table_data(source_engine, target_engine, table_name, batch_size=1000):
    """迁移表数据"""
    # 获取源表记录总数
    with source_engine.connect() as source_conn:
        count = source_conn.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar()
    
    offset = 0
    total_migrated = 0
    
    while offset < count:
        # 分批读取数据
        with source_engine.connect() as source_conn:
            result = source_conn.execute(text(f"SELECT * FROM {table_name} LIMIT {batch_size} OFFSET {offset}"))
            rows = result.fetchall()
            columns = result.keys()
        
        # 分批插入数据
        if rows:
            with target_engine.connect() as target_conn:
                placeholders = ", ".join([f":{col}" for col in columns])
                insert_sql = text(f"INSERT IGNORE INTO {table_name} ({', '.join(columns)}) VALUES ({placeholders})")
                
                for row in rows:
                    target_conn.execute(insert_sql, dict(zip(columns, row)))
                
                target_conn.commit()
                total_migrated += len(rows)
        
        offset += batch_size
    
    return total_migrated

# 启动迁移任务接口
@app.post("/api/migration_tasks/{task_id}/start", response_model=dict)
def start_migration_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(MigrationTask).filter(MigrationTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="迁移任务不存在")
    
    if task.status != "pending":
        raise HTTPException(status_code=400, detail="只有待执行的任务才能启动")
    
    # 更新任务状态为运行中
    task.status = "running"
    task.progress = 0
    
    # 构建任务描述
    task_description = "任务已开始执行...\n"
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
        # 获取源和目标数据源信息
        source = db.query(DataSource).filter(DataSource.id == task.source_id).first()
        target = db.query(DataSource).filter(DataSource.id == task.target_id).first()
        
        # 创建数据库引擎
        source_engine = get_database_engine(source)
        target_engine = get_database_engine(target)
        
        # 获取需要迁移的表
        tables = []
        if task.table_names:
            tables = [t.strip() for t in task.table_names.split(",")]
        else:
            insp = inspect(source_engine)
            tables = insp.get_table_names()
        
        task.log += f"共发现 {len(tables)} 个需要迁移的表\n"
        db.commit()
        
        # 逐个迁移表
        for i, table_name in enumerate(tables):
            task.log += f"\n开始迁移表: {table_name}\n"
            db.commit()
            
            # 迁移表结构
            if task.migrate_structure:
                migrate_table_structure(source_engine, target_engine, table_name)
                task.log += f"✅ 表结构迁移完成\n"
                db.commit()
            
            # 迁移表数据
            if task.migrate_records:
                migrated_count = migrate_table_data(source_engine, target_engine, table_name)
                task.log += f"✅ 数据迁移完成，共迁移 {migrated_count} 条记录\n"
                db.commit()
            
            # 更新进度
            task.progress = int((i + 1) / len(tables) * 100)
            db.commit()
        
        # 迁移完成
        task.status = "completed"
        task.log += "\n🎉 所有表迁移完成！"
        db.commit()
        
        return {"id": task.id, "status": task.status, "progress": task.progress, "log": task.log, "message": "迁移任务已完成"}
        
    except Exception as e:
        task.status = "failed"
        task.log += f"\n❌ 迁移失败: {str(e)}"
        db.commit()
        raise HTTPException(status_code=500, detail=f"迁移失败: {str(e)}")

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
    
    # 这里可以添加实际的数据迁移逻辑
    task.status = "running"
    task.progress = 0
    
    # 构建任务描述
    task_description = "任务已开始执行...\n"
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
    return {"id": task.id, "status": task.status, "progress": task.progress, "log": task.log, "message": "迁移任务已启动"}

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
