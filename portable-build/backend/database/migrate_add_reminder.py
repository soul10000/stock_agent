"""
数据库迁移脚本：为 memos 表添加 reminder_date 字段
"""
import sqlite3
import sys
from pathlib import Path

# 设置输出编码为 UTF-8
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


def migrate():
    """添加 reminder_date 字段到 memos 表"""
    db_path = Path(__file__).parent.parent.parent / "data" / "stock_agent.db"

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        # 检查字段是否已存在
        cursor.execute("PRAGMA table_info(memos)")
        columns = [col[1] for col in cursor.fetchall()]

        if "reminder_date" not in columns:
            print("正在添加 reminder_date 字段...")
            cursor.execute("""
                ALTER TABLE memos
                ADD COLUMN reminder_date DATETIME
            """)
            conn.commit()
            print("[OK] 字段添加成功")
        else:
            print("[OK] reminder_date 字段已存在，跳过")

    except Exception as e:
        conn.rollback()
        print(f"[ERROR] 迁移失败: {e}")
    finally:
        conn.close()


if __name__ == "__main__":
    migrate()
