"""
智能体对话服务
"""
from typing import List, Dict, Optional
from sqlalchemy.orm import Session

from backend.database.sqlite_db import get_all_operations
from backend.database.vector_db import get_vector_store
from backend.services.ai_service import get_ai_service


class AgentService:
    """智能体对话服务类"""

    def __init__(self):
        self.ai_service = get_ai_service()
        self.vector_store = get_vector_store()

    def chat(
        self,
        db: Session,
        query: str,
        history: List[Dict] = None
    ) -> Dict:
        """
        智能体对话

        Args:
            db: 数据库会话
            query: 用户问题
            history: 对话历史

        Returns:
            AI回答和来源
        """
        # 尝试获取查询的向量（可能会失败）
        try:
            query_embedding = self.ai_service.get_embedding(query)

            # 搜索相关内容
            search_results = self.vector_store.search_all(
                query_embedding=query_embedding,
                n_results=5
            )

            # 提取上下文
            context_fundamentals = search_results.get("fundamentals", [])
            context_concepts = search_results.get("concepts", [])
            context_methodologies = search_results.get("methodologies", [])
        except Exception as e:
            # 向量搜索失败，使用空上下文
            context_fundamentals = []
            context_concepts = []
            context_methodologies = []

        # 调用AI生成回答
        answer = self.ai_service.chat_with_context(
            query=query,
            context_fundamentals=context_fundamentals,
            context_concepts=context_concepts,
            context_methodologies=context_methodologies,
            history=history or []
        )

        # 提取来源
        sources = self._extract_sources(
            context_fundamentals[:2],
            context_concepts[:2],
            context_methodologies[:2]
        )

        return {
            "answer": answer,
            "sources": sources
        }

    def _extract_sources(
        self,
        fundamentals: List[Dict],
        concepts: List[Dict],
        methodologies: List[Dict]
    ) -> List[str]:
        """提取来源信息"""
        sources = []

        for f in fundamentals:
            meta = f.get("metadata", {})
            stock = meta.get("stock_name", meta.get("stock_code", ""))
            if stock:
                sources.append(f"基本面: {stock}")

        for c in concepts:
            meta = c.get("metadata", {})
            stock = meta.get("stock_code", "")
            concept = meta.get("concept_name", "")
            if stock and concept:
                sources.append(f"概念: {stock} - {concept}")

        for m in methodologies:
            meta = m.get("metadata", {})
            stock = meta.get("stock_code", "")
            if stock:
                sources.append(f"操作逻辑: {stock}")

        return list(set(sources))  # 去重

    def summarize_methodology(self, db: Session) -> Dict:
        """
        总结用户的方法论

        Args:
            db: 数据库会话

        Returns:
            方法论总结
        """
        # 获取所有操作逻辑
        operations = get_all_operations(db)

        # 转换为字典格式
        operations_data = [
            {
                "stock_code": op.stock_code,
                "operation_logic": op.operation_logic or op.raw_input,
                "methodology": op.methodology
            }
            for op in operations
        ]

        # 获取统计信息
        from backend.database.sqlite_db import get_database_stats
        stats = get_database_stats(db)

        # 使用AI总结
        summary = self.ai_service.summarize_methodology(operations_data)

        return {
            "summary": summary,
            "stock_count": stats["total_stocks"],
            "operation_count": stats["total_operations"],
            "concept_count": stats["unique_concepts"]
        }

    def get_stock_full_info(self, db: Session, stock_code: str) -> Dict:
        """
        获取股票的完整信息（基本面、概念、操作逻辑）

        Args:
            db: 数据库会话
            stock_code: 股票代码

        Returns:
            股票完整信息
        """
        from backend.database.sqlite_db import (
            get_stock, get_fundamental, get_stock_concepts, get_stock_operations
        )

        stock = get_stock(db, stock_code)
        if not stock:
            return {"error": "股票不存在"}

        fundamental = get_fundamental(db, stock_code)
        concepts = get_stock_concepts(db, stock_code)
        operations = get_stock_operations(db, stock_code)

        return {
            "stock_code": stock.stock_code,
            "stock_name": stock.stock_name,
            "fundamental": {
                "core_technology": fundamental.core_technology if fundamental else None,
                "industry_position": fundamental.industry_position if fundamental else None,
                "future_strategy": fundamental.future_strategy if fundamental else None,
                "valuation": fundamental.valuation if fundamental else None,
            } if fundamental else None,
            "concepts": [
                {
                    "name": c.concept_name,
                    "logic": c.hype_logic
                }
                for c in concepts
            ],
            "operations": [
                {
                    "logic": op.operation_logic,
                    "methodology": op.methodology,
                    "created_at": op.created_at.isoformat()
                }
                for op in operations
            ]
        }


# 全局服务实例
_agent_service = None


def get_agent_service() -> AgentService:
    """获取智能体服务实例（单例）"""
    global _agent_service
    if _agent_service is None:
        _agent_service = AgentService()
    return _agent_service
