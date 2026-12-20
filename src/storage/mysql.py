import pymysql
from src.config import settings


def get_connection() -> pymysql.connections.Connection:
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