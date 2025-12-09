import sqlalchemy
from sqlalchemy import create_engine, MetaData, Table, select, insert
from sqlalchemy.exc import SQLAlchemyError
import traceback
import time
from typing import List, Dict, Optional

class DataMigrator:
    def __init__(self):
        self.source_engine = None
        self.target_engine = None
        self.source_metadata = None
        self.target_metadata = None
    
    def connect(self, source_config: Dict, target_config: Dict):
        """
        建立源数据库和目标数据库连接
        """
        try:
            # 创建源数据库连接
            if source_config['type'] == 'mysql':
                source_url = f"mysql+pymysql://{source_config['username']}:{source_config['password']}@{source_config['host']}:{source_config['port']}/{source_config['database']}?charset=utf8mb4"
                self.source_engine = create_engine(source_url)
            elif source_config['type'] == 'sqlserver':
                source_url = f"mssql+pyodbc://{source_config['username']}:{source_config['password']}@{source_config['host']}:{source_config['port']}/{source_config['database']}?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes"
                self.source_engine = create_engine(source_url)
            elif source_config['type'] == 'sqlite':
                source_url = f"sqlite:///{source_config['database']}"
                self.source_engine = create_engine(source_url, connect_args={"check_same_thread": False})
            else:
                raise ValueError(f"不支持的数据库类型: {source_config['type']}")
            
            # 创建目标数据库连接
            if target_config['type'] == 'mysql':
                target_url = f"mysql+pymysql://{target_config['username']}:{target_config['password']}@{target_config['host']}:{target_config['port']}/{target_config['database']}?charset=utf8mb4"
                self.target_engine = create_engine(target_url)
            elif target_config['type'] == 'sqlserver':
                target_url = f"mssql+pyodbc://{target_config['username']}:{target_config['password']}@{target_config['host']}:{target_config['port']}/{target_config['database']}?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes"
                self.target_engine = create_engine(target_url)
            elif target_config['type'] == 'sqlite':
                target_url = f"sqlite:///{target_config['database']}"
                self.target_engine = create_engine(target_url, connect_args={"check_same_thread": False})
            else:
                raise ValueError(f"不支持的数据库类型: {target_config['type']}")
            
            # 初始化元数据
            self.source_metadata = MetaData()
            self.target_metadata = MetaData()
            
            # 测试连接
            with self.source_engine.connect() as conn:
                print("源数据库连接成功")
            with self.target_engine.connect() as conn:
                print("目标数据库连接成功")
                
            return True, "数据库连接成功"
            
        except Exception as e:
            return False, f"数据库连接失败: {str(e)}"
    
    def get_table_names(self) -> List[str]:
        """
        获取源数据库所有表名
        """
        if not self.source_engine:
            raise Exception("源数据库未连接")
        
        inspector = sqlalchemy.inspect(self.source_engine)
        return inspector.get_table_names()
    
    def migrate_table_structure(self, table_names: Optional[List[str]] = None):
        """
        迁移表结构
        """
        if not self.source_engine or not self.target_engine:
            raise Exception("数据库未连接")
        
        # 获取源数据库元数据
        self.source_metadata.reflect(bind=self.source_engine)
        
        # 确定需要迁移的表
        if not table_names:
            table_names = self.get_table_names()
        
        created_tables = []
        skipped_tables = []
        
        for table_name in table_names:
            if table_name not in self.source_metadata.tables:
                skipped_tables.append(f"表 {table_name} 不存在于源数据库")
                continue
                
            try:
                table = self.source_metadata.tables[table_name]
                
                # 检查表是否已存在于目标数据库
                target_inspector = sqlalchemy.inspect(self.target_engine)
                if table_name in target_inspector.get_table_names():
                    skipped_tables.append(f"表 {table_name} 已存在于目标数据库")
                    continue
                
                # 创建表
                table.create(bind=self.target_engine)
                created_tables.append(f"表 {table_name} 结构创建成功")
                
            except Exception as e:
                skipped_tables.append(f"表 {table_name} 创建失败: {str(e)}")
        
        return created_tables, skipped_tables
    
    def migrate_table_data(self, table_names: Optional[List[str]] = None, batch_size: int = 1000):
        """
        迁移表数据
        """
        if not self.source_engine or not self.target_engine:
            raise Exception("数据库未连接")
        
        # 获取元数据
        self.source_metadata.reflect(bind=self.source_engine)
        self.target_metadata.reflect(bind=self.target_engine)
        
        # 确定需要迁移的表
        if not table_names:
            table_names = self.get_table_names()
        
        migrated_counts = {}
        failed_tables = []
        
        for table_name in table_names:
            if table_name not in self.source_metadata.tables:
                failed_tables.append(f"表 {table_name} 不存在于源数据库")
                continue
                
            if table_name not in self.target_metadata.tables:
                failed_tables.append(f"表 {table_name} 不存在于目标数据库，请先迁移表结构")
                continue
                
            try:
                source_table = self.source_metadata.tables[table_name]
                target_table = self.target_metadata.tables[table_name]
                
                # 获取总行数
                with self.source_engine.connect() as conn:
                    count = conn.execute(select(sqlalchemy.func.count()).select_from(source_table)).scalar()
                    migrated_counts[table_name] = {"total": count, "migrated": 0}
                
                # 分批迁移数据
                offset = 0
                total_migrated = 0
                
                while offset < count:
                    with self.source_engine.connect() as source_conn:
                        # 分批查询数据
                        result = source_conn.execute(select(source_table).offset(offset).limit(batch_size))
                        rows = result.fetchall()
                        
                        if not rows:
                            break
                        
                        # 插入到目标数据库
                        with self.target_engine.connect() as target_conn:
                            target_conn.execute(insert(target_table), [dict(row._mapping) for row in rows])
                            target_conn.commit()
                        
                        offset += batch_size
                        total_migrated += len(rows)
                        migrated_counts[table_name]["migrated"] = total_migrated
                        
                        # 短暂休眠避免数据库压力过大
                        time.sleep(0.1)
                
                migrated_counts[table_name]["status"] = "completed"
                
            except Exception as e:
                failed_tables.append(f"表 {table_name} 数据迁移失败: {str(e)}")
                migrated_counts[table_name]["status"] = "failed"
                migrated_counts[table_name]["error"] = str(e)
        
        return migrated_counts, failed_tables
    
    def full_migration(self, table_names: Optional[List[str]] = None, migrate_structure: bool = True, migrate_records: bool = True):
        """
        完整的数据迁移
        """
        try:
            result = {}
            
            if migrate_structure:
                created, skipped = self.migrate_table_structure(table_names)
                result["structure"] = {
                    "created": created,
                    "skipped": skipped
                }
            
            if migrate_records:
                migrated, failed = self.migrate_table_data(table_names)
                result["data"] = {
                    "migrated": migrated,
                    "failed": failed
                }
            
            return True, "迁移完成", result
            
        except Exception as e:
            traceback.print_exc()
            return False, f"迁移失败: {str(e)}", {}
    
    def close_connections(self):
        """
        关闭数据库连接
        """
        if self.source_engine:
            self.source_engine.dispose()
        if self.target_engine:
            self.target_engine.dispose()
