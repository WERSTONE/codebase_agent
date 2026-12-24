"""MySQL 连接封装与 `files` 指纹表初始化。"""

import pymysql

from src.config import settings


def get_connection() -> pymysql.connections.Connection:
    """创建并返回一个 MySQL 连接。

    使用 `DictCursor`，使查询结果以列名为 key 的字典返回，便于 `FingerprintRecord`
    直接按字段名取值。
    """
    return pymysql.connect(
        host=settings.mysql_host,
        port=settings.mysql_port,
        user=settings.mysql_user,
        password=settings.mysql_password,
        database=settings.mysql_database,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


def init_db(conn) -> None:
    """幂等创建 `files` 表并提交事务。

    表保存每个文件的路径、内容指纹（SHA-256）、大小、修改时间与索引状态；
    `path` 唯一，供 D2 增量 diff 与失败/删除状态流转使用。
    """
    with conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS files(
            id BIGINT PRIMARY KEY AUTO_INCREMENT,
            path VARCHAR(512) NOT NULL UNIQUE,
            sha256 CHAR(64) NOT NULL,
            size_bytes INT,
            mtime DATETIME,
            last_indexed_at DATETIME NULL,
            status ENUM('indexed', 'failed', 'deleted') DEFAULT 'indexed',
            error_message TEXT NULL)
            ENGINE=InnoDB DEFAULT
            CHARSET=utf8mb4
            """
        )
        conn.commit()
