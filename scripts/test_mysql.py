"""D1 冒烟脚本：验证 MySQL 容器可连接并查询版本/当前库。"""

import os

import pymysql
from dotenv import load_dotenv

load_dotenv()

conn = pymysql.connect(
    host=os.getenv("MYSQL_HOST", "127.0.0.1"),
    port=int(os.getenv("MYSQL_PORT", "3306")),
    user=os.getenv("MYSQL_USER", "root"),
    password=os.getenv("MYSQL_PASSWORD", "root"),
    database=os.getenv("MYSQL_DATABASE", "codebase_agent"),
    connect_timeout=5,
)

try:
    with conn.cursor() as cur:
        cur.execute("SELECT VERSION(), DATABASE()")
        print(cur.fetchone())
        print("OK")
finally:
    conn.close()
