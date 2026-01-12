"""
基本面信息处理服务
"""
from typing import Dict, Optional
from sqlalchemy.orm import Session

from backend.database.sqlite_db import (
    create_fundamental, get_fundamental, get_stock
)
from backend.database.vector_db import get_vector_store
from backend.services.ai_service import get_ai_service


class FundamentalService:
    """基本面信息处理服务类"""

    def __init__(self):
        self.ai_service = get_ai_service()
        self.vector_store = get_vector_store()

    def process_fundamental(
        self,
        db: Session,
        stock_code: str,
        raw_input: str,
        stock_name: str = None
    ) -> Dict:
        """
        处理基本面信息（直接保存，不经过 AI 解析）

        Args:
            db: 数据库会话
            stock_code: 股票代码
            raw_input: 用户原始输入
            stock_name: 股票名称（可选）

        Returns:
            处理后的基本面信息
        """
        # 使用用户提供的股票名称，或使用默认值
        if not stock_name:
            stock_name = f"股票{stock_code}"

        # 直接保存到SQLite，不经过AI解析
        fundamental = create_fundamental(
            db=db,
            stock_code=stock_code,
            stock_name=stock_name,
            raw_input=raw_input,
            core_technology=None,  # 不解析，保存为空
            industry_position=None,
            future_strategy=None,
            subsidiary_info=None,
            merger_plans=None,
            valuation=None
        )

        # 尝试生成向量并保存到ChromaDB（如果AI服务可用）
        try:
            # 使用原始输入作为内容
            embedding = self.ai_service.get_embedding(raw_input)
            self.vector_store.add_fundamental(
                stock_code=stock_code,
                stock_name=stock_name,
                content=raw_input,
                embedding=embedding
            )
            self.vector_store.persist()
        except Exception as e:
            # 向量化失败不影响主流程
            print(f"警告: 向量化失败，已跳过: {str(e)}")

        # 清除智能体上下文缓存，确保新数据能被及时加载
        from backend.services.agent_simple import get_simple_agent_service
        agent_service = get_simple_agent_service()
        agent_service.clear_context_cache()
        print(f"[OK] Cleared agent context cache")

        return {
            "id": fundamental.id,
            "stock_code": fundamental.stock_code,
            "stock_name": stock_name,
            "core_technology": fundamental.core_technology,
            "industry_position": fundamental.industry_position,
            "future_strategy": fundamental.future_strategy,
            "subsidiary_info": fundamental.subsidiary_info,
            "merger_plans": fundamental.merger_plans,
            "valuation": fundamental.valuation,
            "raw_input": raw_input,
            "created_at": fundamental.created_at.isoformat(),
            "updated_at": fundamental.updated_at.isoformat() if fundamental.updated_at else None
        }

    def _format_fundamental_content(self, parsed: Dict) -> str:
        """格式化基本面内容为可搜索的文本"""
        parts = []
        for key, value in parsed.items():
            if value and value != "未提及" and key != "stock_name":
                label = {
                    "core_technology": "核心技术",
                    "industry_position": "行业地位",
                    "future_strategy": "未来发展战略",
                    "subsidiary_info": "子公司信息",
                    "merger_plans": "收购并购计划",
                    "valuation": "估值"
                }.get(key, key)
                parts.append(f"{label}: {value}")

        return "\n".join(parts)

    def get_fundamental_info(self, db: Session, stock_code: str) -> Optional[Dict]:
        """获取股票基本面信息"""
        fundamental = get_fundamental(db, stock_code)
        if not fundamental:
            return None

        stock = get_stock(db, stock_code)

        return {
            "id": fundamental.id,
            "stock_code": fundamental.stock_code,
            "stock_name": stock.stock_name if stock else "",
            "core_technology": fundamental.core_technology,
            "industry_position": fundamental.industry_position,
            "future_strategy": fundamental.future_strategy,
            "subsidiary_info": fundamental.subsidiary_info,
            "merger_plans": fundamental.merger_plans,
            "valuation": fundamental.valuation,
            "raw_input": fundamental.raw_input,
            "created_at": fundamental.created_at.isoformat(),
            "updated_at": fundamental.updated_at.isoformat() if fundamental.updated_at else None
        }

    def update_fundamental(
        self,
        db: Session,
        stock_code: str,
        **kwargs
    ) -> Optional[Dict]:
        """更新基本面信息"""
        fundamental = get_fundamental(db, stock_code)
        if not fundamental:
            return None

        # 更新字段
        for key, value in kwargs.items():
            if hasattr(fundamental, key) and value is not None:
                setattr(fundamental, key, value)

        db.commit()
        db.refresh(fundamental)

        return {
            "id": fundamental.id,
            "stock_code": fundamental.stock_code,
            "updated": True
        }


# 全局服务实例
_fundamental_service = None


def get_fundamental_service() -> FundamentalService:
    """获取基本面服务实例（单例）"""
    global _fundamental_service
    if _fundamental_service is None:
        _fundamental_service = FundamentalService()
    return _fundamental_service
