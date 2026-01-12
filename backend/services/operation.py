"""
操作逻辑服务
"""
from typing import List, Dict, Optional
from sqlalchemy.orm import Session

from backend.database.sqlite_db import (
    create_stock, create_operation, get_stock_operations
)
from backend.database.vector_db import get_vector_store
from backend.services.ai_service import get_ai_service


class OperationService:
    """操作逻辑服务类"""

    def __init__(self):
        self.ai_service = get_ai_service()
        self.vector_store = get_vector_store()

    def add_operation(
        self,
        db: Session,
        stock_code: str,
        raw_input: str,
        stock_name: str = None
    ) -> Dict:
        """
        添加操作逻辑（直接保存，不经过AI解析）

        Args:
            db: 数据库会话
            stock_code: 股票代码
            raw_input: 用户原始输入
            stock_name: 股票名称（可选）

        Returns:
            创建的操作逻辑信息
        """
        # 直接保存到SQLite，不经过AI解析
        operation = create_operation(
            db=db,
            stock_code=stock_code,
            stock_name=stock_name or f"股票{stock_code}",
            raw_input=raw_input,
            operation_logic=None,  # 不解析，直接保存原始内容
            methodology=None
        )

        return {
            "id": operation.id,
            "stock_code": operation.stock_code,
            "operation_logic": operation.operation_logic,
            "methodology": operation.methodology,
            "raw_input": raw_input,
            "created_at": operation.created_at.isoformat()
        }

    def get_stock_operations_info(self, db: Session, stock_code: str) -> List[Dict]:
        """获取股票的所有操作逻辑"""
        from backend.database.sqlite_db import get_stock
        operations = get_stock_operations(db, stock_code)

        # 获取股票名称
        stock = get_stock(db, stock_code)
        stock_name = stock.stock_name if stock else ""

        return [
            {
                "id": op.id,
                "stock_code": op.stock_code,
                "stock_name": stock_name,
                "operation_logic": op.operation_logic,
                "methodology": op.methodology,
                "raw_input": op.raw_input,
                "created_at": op.created_at.isoformat()
            }
            for op in operations
        ]

    def get_all_operations(self, db: Session) -> List[Dict]:
        """获取所有操作逻辑"""
        from backend.database.sqlite_db import get_all_operations
        operations = get_all_operations(db)

        return [
            {
                "id": op.id,
                "stock_code": op.stock_code,
                "operation_logic": op.operation_logic,
                "methodology": op.methodology,
                "created_at": op.created_at.isoformat()
            }
            for op in operations
        ]


# 全局服务实例
_operation_service = None


def get_operation_service() -> OperationService:
    """获取操作逻辑服务实例（单例）"""
    global _operation_service
    if _operation_service is None:
        _operation_service = OperationService()
    return _operation_service
