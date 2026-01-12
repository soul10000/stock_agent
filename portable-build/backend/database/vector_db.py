"""
向量数据库操作模块（已禁用 ChromaDB）

由于 ChromaDB 在当前环境下不稳定，已禁用向量搜索功能。
所有向量相关方法返回空结果，不影响其他功能使用。
"""
from typing import List, Dict


class VectorStore:
    """向量数据库管理类（已禁用）"""

    def __init__(self):
        """初始化（禁用状态）"""
        self._disabled = True

    def add_fundamental(self, stock_code: str, stock_name: str, content: str, embedding: List[float]):
        """添加基本面向量（已禁用）"""
        pass

    def add_concept(self, stock_code: str, concept_name: str, content: str, embedding: List[float]):
        """添加概念向量（已禁用）"""
        pass

    def add_methodology(self, stock_code: str, content: str, embedding: List[float], operation_type: str = "operation"):
        """添加操作方法论向量（已禁用）"""
        pass

    def search_fundamentals(self, query_embedding: List[float], n_results: int = 5, stock_code: str = None) -> List[Dict]:
        """搜索基本面信息（已禁用，返回空）"""
        return []

    def search_concepts(self, query_embedding: List[float], n_results: int = 10) -> List[Dict]:
        """搜索概念（已禁用，返回空）"""
        return []

    def search_methodologies(self, query_embedding: List[float], n_results: int = 10, stock_code: str = None) -> List[Dict]:
        """搜索操作方法论（已禁用，返回空）"""
        return []

    def search_all(self, query_embedding: List[float], n_results: int = 5) -> Dict[str, List[Dict]]:
        """搜索所有相关内容（已禁用，返回空）"""
        return {
            "fundamentals": [],
            "concepts": [],
            "methodologies": []
        }

    def get_stock_vectors(self, stock_code: str) -> Dict:
        """获取指定股票的所有向量数据（已禁用，返回空）"""
        return {
            "fundamentals": [],
            "concepts": [],
            "methodologies": []
        }

    def delete_stock(self, stock_code: str):
        """删除股票相关的所有向量数据（已禁用）"""
        pass

    def persist(self):
        """持久化数据（已禁用）"""
        pass


# 全局向量存储实例
_vector_store = None


def get_vector_store() -> VectorStore:
    """获取向量存储实例（单例）"""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store
