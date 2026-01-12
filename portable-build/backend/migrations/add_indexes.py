# -*- coding: utf-8 -*-
"""
数据库索引迁移脚本
为现有数据库添加性能优化索引
"""
import sqlite3
import os
import sys
from pathlib import Path

# 设置编码输出
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 数据库路径 (项目根目录下的 data 文件夹)
DB_PATH = Path(__file__).parent.parent.parent / "data" / "stock_agent.db"


def migrate_indexes():
    """添加所有索引到数据库"""

    if not DB_PATH.exists():
        print(f"[ERROR] Database file not found: {DB_PATH}")
        return

    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()

    # 定义所有需要创建的索引
    indexes = [
        # Fundamental 表索引
        ("CREATE INDEX IF NOT EXISTS idx_fundamental_code ON fundamentals(stock_code)", "fundamentals.stock_code"),
        ("CREATE INDEX IF NOT EXISTS idx_fundamental_created ON fundamentals(created_at)", "fundamentals.created_at"),

        # StockConcept 表索引
        ("CREATE INDEX IF NOT EXISTS idx_concept_code ON stock_concepts(stock_code)", "stock_concepts.stock_code"),
        ("CREATE INDEX IF NOT EXISTS idx_concept_name ON stock_concepts(concept_name)", "stock_concepts.concept_name"),
        ("CREATE INDEX IF NOT EXISTS idx_concept_code_name ON stock_concepts(stock_code, concept_name)", "stock_concepts(stock_code, concept_name)"),

        # Operation 表索引
        ("CREATE INDEX IF NOT EXISTS idx_operation_code ON operations(stock_code)", "operations.stock_code"),
        ("CREATE INDEX IF NOT EXISTS idx_operation_created ON operations(created_at)", "operations.created_at"),

        # Memo 表索引
        ("CREATE INDEX IF NOT EXISTS idx_memo_reminder ON memos(reminder_date)", "memos.reminder_date"),
        ("CREATE INDEX IF NOT EXISTS idx_memo_pinned ON memos(is_pinned)", "memos.is_pinned"),
        ("CREATE INDEX IF NOT EXISTS idx_memo_updated ON memos(updated_at)", "memos.updated_at"),
    ]

    print("=" * 50)
    print("Starting index migration...")
    print("=" * 50)

    success_count = 0
    skip_count = 0

    for sql, description in indexes:
        try:
            cursor.execute(sql)
            success_count += 1
            print(f"[OK] Created index: {description}")
        except sqlite3.Error as e:
            skip_count += 1
            print(f"[SKIP] {description}: {e}")

    conn.commit()
    conn.close()

    print("=" * 50)
    print(f"Migration complete! Success: {success_count}, Skip: {skip_count}")
    print("=" * 50)


def verify_indexes():
    """验证索引是否创建成功"""
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'")
    indexes = cursor.fetchall()

    conn.close()

    print("\n[INFO] Current custom indexes in database:")
    for idx in indexes:
        print(f"  - {idx[0]}")

    print(f"\nTotal: {len(indexes)} indexes")


if __name__ == "__main__":
    migrate_indexes()
    verify_indexes()
