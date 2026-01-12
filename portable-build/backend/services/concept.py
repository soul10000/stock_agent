"""
概念管理服务

专注于概念数据的管理和查询，服务于个股分析和操作总结。
核心功能：上传表格 → 解析 → 存储 → 便于调用

功能特性：
- 去重：同一概念中同一股票只保留一条记录
- 增删改查：完整的 CRUD 操作
"""
from typing import List, Dict, Optional
from sqlalchemy.orm import Session, joinedload

from backend.database.sqlite_db import (
    create_stock, create_concept,
    get_stock_concepts, get_concept_stocks, get_all_concepts
)
from backend.models.stock import StockConcept


class ConceptService:
    """概念管理服务类"""

    def add_concept(
        self,
        db: Session,
        stock_code: str,
        concept_name: str,
        hype_logic: str = None,
        source: str = None,
        category: str = None,
        business_related: str = None,
        skip_duplicate: bool = True
    ) -> Dict:
        """
        添加单个概念

        Args:
            db: 数据库会话
            stock_code: 股票代码
            concept_name: 概念名称（一级分类）
            category: 细分分类（二级分类）
            business_related: 业务相关描述
            hype_logic: 炒作逻辑（可自动生成）
            source: 信息来源
            skip_duplicate: 是否跳过重复数据（默认True）

        Returns:
            创建的概念信息
        """
        # 如果没有炒作逻辑，自动生成
        if not hype_logic:
            hype_logic = self._generate_hype_logic(category, business_related)

        # 检查是否重复
        if skip_duplicate:
            existing = db.query(StockConcept).filter(
                StockConcept.stock_code == stock_code,
                StockConcept.concept_name == concept_name
            ).first()
            if existing:
                return {
                    "success": False,
                    "message": f"股票 {stock_code} 已存在概念 {concept_name}",
                    "id": existing.id,
                    "is_duplicate": True
                }

        # 创建股票记录（如果不存在）
        create_stock(db, stock_code, stock_code)

        # 保存到数据库
        concept = create_concept(
            db=db,
            stock_code=stock_code,
            concept_name=concept_name,
            category=category,
            business_related=business_related,
            hype_logic=hype_logic,
            source=source
        )

        return {
            "success": True,
            "id": concept.id,
            "stock_code": concept.stock_code,
            "concept_name": concept.concept_name,
            "category": concept.category,
            "business_related": concept.business_related,
            "hype_logic": concept.hype_logic,
            "source": concept.source,
            "created_at": concept.created_at.isoformat()
        }

    def batch_add_concepts(
        self,
        db: Session,
        concepts_data: List[Dict],
        skip_duplicate: bool = True
    ) -> Dict:
        """
        批量添加概念（从表格解析）

        Args:
            db: 数据库会话
            concepts_data: 概念数据列表
            skip_duplicate: 是否跳过重复数据

        Returns:
            批量添加结果
        """
        results = []
        success_count = 0
        duplicate_count = 0
        errors = []

        for i, data in enumerate(concepts_data):
            try:
                result = self.add_concept(
                    db=db,
                    stock_code=data["stock_code"],
                    concept_name=data["concept_name"],
                    category=data.get("category"),
                    business_related=data.get("business_related"),
                    hype_logic=data.get("hype_logic"),
                    source=data.get("source"),
                    skip_duplicate=skip_duplicate
                )

                if result.get("is_duplicate"):
                    duplicate_count += 1
                    results.append({"row": i + 1, "status": "duplicate", **result})
                elif result.get("success"):
                    success_count += 1
                    results.append({"row": i + 1, "status": "success", **result})
                else:
                    errors.append({
                        "row": i + 1,
                        "stock_code": data.get("stock_code"),
                        "error": result.get("message", "未知错误")
                    })

            except Exception as e:
                errors.append({
                    "row": i + 1,
                    "stock_code": data.get("stock_code"),
                    "error": str(e)
                })

        return {
            "success": True,
            "total": len(concepts_data),
            "success_count": success_count,
            "duplicate_count": duplicate_count,
            "error_count": len(errors),
            "results": results,
            "errors": errors
        }

    def update_concept(
        self,
        db: Session,
        concept_id: int,
        category: str = None,
        business_related: str = None,
        hype_logic: str = None,
        source: str = None
    ) -> Dict:
        """
        更新概念信息

        Args:
            db: 数据库会话
            concept_id: 概念ID
            category: 细分分类
            business_related: 业务相关描述
            hype_logic: 炒作逻辑
            source: 信息来源

        Returns:
            更新后的概念信息
        """
        concept = db.query(StockConcept).filter(StockConcept.id == concept_id).first()

        if not concept:
            return {
                "success": False,
                "message": f"概念ID {concept_id} 不存在"
            }

        # 更新字段
        if category is not None:
            concept.category = category
        if business_related is not None:
            concept.business_related = business_related
        if hype_logic is not None:
            concept.hype_logic = hype_logic
        elif category is not None or business_related is not None:
            # 如果没有提供炒作逻辑，但有其他字段更新，自动重新生成
            concept.hype_logic = self._generate_hype_logic(
                concept.category,
                concept.business_related
            )
        if source is not None:
            concept.source = source

        db.commit()
        db.refresh(concept)

        return {
            "success": True,
            "id": concept.id,
            "stock_code": concept.stock_code,
            "concept_name": concept.concept_name,
            "category": concept.category,
            "business_related": concept.business_related,
            "hype_logic": concept.hype_logic,
            "source": concept.source,
            "created_at": concept.created_at.isoformat()
        }

    def delete_concept(self, db: Session, concept_id: int) -> Dict:
        """
        删除概念

        Args:
            db: 数据库会话
            concept_id: 概念ID

        Returns:
            删除结果
        """
        concept = db.query(StockConcept).filter(StockConcept.id == concept_id).first()

        if not concept:
            return {
                "success": False,
                "message": f"概念ID {concept_id} 不存在"
            }

        stock_code = concept.stock_code
        concept_name = concept.concept_name

        db.delete(concept)
        db.commit()

        return {
            "success": True,
            "message": f"已删除股票 {stock_code} 的概念 {concept_name}"
        }

    def get_concept_by_id(self, db: Session, concept_id: int) -> Dict:
        """
        根据ID获取单个概念

        Args:
            db: 数据库会话
            concept_id: 概念ID

        Returns:
            概念详情
        """
        concept = db.query(StockConcept).filter(StockConcept.id == concept_id).first()

        if not concept:
            return {
                "success": False,
                "message": f"概念ID {concept_id} 不存在"
            }

        return {
            "success": True,
            "id": concept.id,
            "stock_code": concept.stock_code,
            "concept_name": concept.concept_name,
            "category": concept.category,
            "business_related": concept.business_related,
            "hype_logic": concept.hype_logic,
            "source": concept.source,
            "created_at": concept.created_at.isoformat()
        }

    def _generate_hype_logic(self, category: str, business_related: str) -> str:
        """生成炒作逻辑"""
        parts = []
        if category:
            parts.append(f"【分类】{category}")
        if business_related:
            parts.append(f"【业务】{business_related}")
        return " | ".join(parts) if parts else ""

    def get_stock_concepts_info(self, db: Session, stock_code: str) -> List[Dict]:
        """
        获取股票的所有概念

        返回格式便于后续调用分析
        """
        concepts = get_stock_concepts(db, stock_code)

        return [
            {
                "id": c.id,
                "stock_code": c.stock_code,
                "concept_name": c.concept_name,  # 一级分类
                "category": c.category,           # 二级分类
                "business_related": c.business_related,
                "hype_logic": c.hype_logic,
                "source": c.source,
                "created_at": c.created_at.isoformat()
            }
            for c in concepts
        ]

    def get_concept_stocks_info(self, db: Session, concept_name: str) -> Dict:
        """获取某概念下的所有股票及其详细信息（使用 joinedload 修复 N+1 查询）"""
        # 使用 joinedload 预加载关联的 Stock 对象，避免 N+1 查询
        concepts = db.query(StockConcept).options(
            joinedload(StockConcept.stock)
        ).filter(
            StockConcept.concept_name == concept_name
        ).all()

        # 返回完整信息，包括概念详情（用于显示和删除）
        return {
            "concept_name": concept_name,
            "stocks": [
                {
                    "stock_code": c.stock_code,
                    "stock_name": c.stock.stock_name if c.stock else "",
                    "concept_id": c.id,
                    "category": c.category,
                    "business_related": c.business_related,
                    "hype_logic": c.hype_logic,
                    "source": c.source,
                    "created_at": c.created_at.isoformat() if c.created_at else None
                }
                for c in concepts
            ]
        }

    def get_all_concepts(self, db: Session) -> List[Dict]:
        """
        获取所有概念（按概念分组）

        便于查看每个概念包含哪些股票
        """
        concepts = get_all_concepts(db)

        # 按概念名称分组
        concept_groups = {}
        for c in concepts:
            if c.concept_name not in concept_groups:
                concept_groups[c.concept_name] = {
                    "concept_name": c.concept_name,
                    "stock_count": 0,
                    "stocks": []
                }
            concept_groups[c.concept_name]["stock_count"] += 1
            concept_groups[c.concept_name]["stocks"].append(c.stock_code)

        return list(concept_groups.values())

    def get_stock_summary_by_concepts(self, db: Session, stock_code: str) -> Dict:
        """
        获取股票的概念汇总

        便于后续分析：该股票涉及哪些概念，每个概念的分类和业务
        """
        concepts = get_stock_concepts(db, stock_code)

        # 按一级分类分组
        summary = {
            "stock_code": stock_code,
            "concepts": {}
        }

        for c in concepts:
            if c.concept_name not in summary["concepts"]:
                summary["concepts"][c.concept_name] = {
                    "concept_name": c.concept_name,
                    "categories": [],
                    "business_items": [],
                    "sources": set()
                }

            if c.category and c.category not in summary["concepts"][c.concept_name]["categories"]:
                summary["concepts"][c.concept_name]["categories"].append(c.category)

            if c.business_related:
                summary["concepts"][c.concept_name]["business_items"].append(c.business_related)

            if c.source:
                summary["concepts"][c.concept_name]["sources"].add(c.source)

        # 转换 set 为 list
        for concept_name in summary["concepts"]:
            summary["concepts"][concept_name]["sources"] = list(summary["concepts"][concept_name]["sources"])

        return summary


# 全局服务实例
_concept_service = None


def get_concept_service() -> ConceptService:
    """获取概念服务实例（单例）"""
    global _concept_service
    if _concept_service is None:
        _concept_service = ConceptService()
    return _concept_service
