from sqlalchemy import create_engine
import traceback

def test_connection(db_type: str, host: str, port: int, database: str, username: str, password: str) -> tuple[bool, str]:
    """
    测试数据库连接
    """
    try:
        if db_type == 'mysql':
            url = f"mysql+pymysql://{username}:{password}@{host}:{port}/{database}?charset=utf8mb4"
            engine = create_engine(url)
        elif db_type == 'sqlserver':
            url = f"mssql+pyodbc://{username}:{password}@{host}:{port}/{database}?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes"
            engine = create_engine(url)
        elif db_type == 'sqlite':
            url = f"sqlite:///{database}"
            engine = create_engine(url, connect_args={"check_same_thread": False})
        else:
            return False, f"不支持的数据库类型: {db_type}"
        
        # 测试连接
        with engine.connect():
            return True, "数据库连接成功"
            
    except Exception as e:
        traceback.print_exc()
        return False, f"数据库连接失败: {str(e)}"
