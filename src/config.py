"""应用配置：从 .env 与环境变量加载 MySQL 连接参数。

注意：`load_dotenv()` 必须先于 `Settings` 类定义执行；类属性表达式在类定义时求值。
"""

import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """运行时配置容器，字段在模块导入时从环境变量读取一次。"""

    mysql_host: str = os.getenv("MYSQL_HOST", "127.0.0.1")
    mysql_port: int = int(os.getenv("MYSQL_PORT", "3306"))
    mysql_user: str = os.getenv("MYSQL_USER", "root")
    mysql_password: str = os.getenv("MYSQL_PASSWORD", "root")
    mysql_database: str = os.getenv("MYSQL_DATABASE", "codebase_agent")


settings = Settings()
