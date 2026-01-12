"""
SQLite数据库操作模块（性能优化版）
"""
from typing import List, Optional
from datetime import datetime
from sqlalchemy import create_engine, and_, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from contextlib import contextmanager

from backend.config import settings
from backend.models.stock import Base, Stock, Fundamental, StockConcept, Operation, AgentPrompt, Memo

# 创建数据库引擎（优化配置）
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {},
    poolclass=QueuePool,
    pool_size=10,           # 连接池大小
    max_overflow=20,         # 最大溢出连接数
    echo=False               # 关闭SQL日志
)

# 启用 SQLite 性能优化（WAL 模式、缓存）
if "sqlite" in settings.database_url:
    try:
        _connection = engine.connect()
        # WAL 模式：提高并发性能
        _connection.execute(text("PRAGMA journal_mode=WAL"))
        # 同步模式：NORMAL 平衡性能和安全
        _connection.execute(text("PRAGMA synchronous=NORMAL"))
        # 缓存大小：64MB（-64000 表示 64MB * 1024）
        _connection.execute(text("PRAGMA cache_size=-64000"))
        # 临时存储在内存中
        _connection.execute(text("PRAGMA temp_store=MEMORY"))
        _connection.close()
    except Exception as e:
        print(f"SQLite 优化配置失败: {e}")

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """初始化数据库，创建所有表"""
    Base.metadata.create_all(bind=engine)

    # 添加新列（如果不存在）
    from sqlalchemy import inspect, text
    inspector = inspect(engine)

    # 检查 fundamentals 表是否有 updated_at 列
    columns = [col['name'] for col in inspector.get_columns('fundamentals')]
    if 'updated_at' not in columns:
        with engine.connect() as conn:
            conn.execute(text("ALTER TABLE fundamentals ADD COLUMN updated_at DATETIME"))
            conn.commit()
        print("已添加 fundamentals.updated_at 列")

    print("数据库初始化完成")


def get_db():
    """获取数据库会话（FastAPI依赖注入）"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ==================== 股票基础操作 ====================
def create_stock(db: Session, stock_code: str, stock_name: str) -> Stock:
    """创建股票记录（如果不存在），或更新股票名称"""
    stock = db.query(Stock).filter(Stock.stock_code == stock_code).first()
    if not stock:
        stock = Stock(stock_code=stock_code, stock_name=stock_name)
        db.add(stock)
        db.commit()
        db.refresh(stock)
    else:
        # 如果股票已存在但名称为空或默认名称，则更新
        if stock_name and not stock_name.startswith("股票"):
            if not stock.stock_name or stock.stock_name.startswith("股票"):
                stock.stock_name = stock_name
                db.commit()
                db.refresh(stock)
    return stock


def get_stock(db: Session, stock_code: str) -> Optional[Stock]:
    """获取股票信息"""
    return db.query(Stock).filter(Stock.stock_code == stock_code).first()


def get_all_stocks(db: Session) -> List[Stock]:
    """获取所有股票"""
    return db.query(Stock).all()


# ==================== 基本面操作 ====================
def create_fundamental(
    db: Session,
    stock_code: str,
    stock_name: str,
    raw_input: str,
    core_technology: str = None,
    industry_position: str = None,
    future_strategy: str = None,
    subsidiary_info: str = None,
    merger_plans: str = None,
    valuation: str = None
) -> Fundamental:
    """创建基本面信息"""
    # 先创建或获取股票
    create_stock(db, stock_code, stock_name)

    # 创建基本面记录
    fundamental = Fundamental(
        stock_code=stock_code,
        raw_input=raw_input,
        core_technology=core_technology,
        industry_position=industry_position,
        future_strategy=future_strategy,
        subsidiary_info=subsidiary_info,
        merger_plans=merger_plans,
        valuation=valuation
    )
    db.add(fundamental)
    db.commit()
    db.refresh(fundamental)
    return fundamental


def get_fundamental(db: Session, stock_code: str) -> Optional[Fundamental]:
    """获取股票的基本面信息（最新的）"""
    return db.query(Fundamental).filter(
        Fundamental.stock_code == stock_code
    ).order_by(Fundamental.created_at.desc()).first()


def get_all_fundamentals(db: Session) -> List[Fundamental]:
    """获取所有基本面信息"""
    return db.query(Fundamental).all()


def search_fundamental(db: Session, keyword: str) -> Optional[dict]:
    """通过股票代码或名称搜索基本面信息"""
    # 首先尝试按股票代码精确搜索或模糊搜索
    fundamental = db.query(Fundamental).join(Stock).filter(
        Stock.stock_code.like(f"%{keyword}%")
    ).order_by(Fundamental.created_at.desc()).first()

    if not fundamental:
        # 按代码没找到，尝试按股票名称模糊搜索
        fundamental = db.query(Fundamental).join(Stock).filter(
            Stock.stock_name.like(f"%{keyword}%")
        ).order_by(Fundamental.created_at.desc()).first()

    if fundamental:
        return {
            "id": fundamental.id,
            "stock_code": fundamental.stock_code,
            "stock_name": fundamental.stock.stock_name,
            "core_technology": fundamental.core_technology,
            "industry_position": fundamental.industry_position,
            "future_strategy": fundamental.future_strategy,
            "subsidiary_info": fundamental.subsidiary_info,
            "merger_plans": fundamental.merger_plans,
            "valuation": fundamental.valuation,
            "raw_input": fundamental.raw_input,
            "created_at": fundamental.created_at.isoformat() if fundamental.created_at else None,
            "updated_at": fundamental.updated_at.isoformat() if fundamental.updated_at else None
        }
    return None


# ==================== 概念操作 ====================
def create_concept(
    db: Session,
    stock_code: str,
    concept_name: str,
    hype_logic: str = None,
    source: str = None,
    category: str = None,
    business_related: str = None
) -> StockConcept:
    """创建概念关联"""
    concept = StockConcept(
        stock_code=stock_code,
        concept_name=concept_name,
        category=category,
        business_related=business_related,
        hype_logic=hype_logic,
        source=source
    )
    db.add(concept)
    db.commit()
    db.refresh(concept)
    return concept


def batch_create_concepts(db: Session, concepts: List[dict]) -> List[StockConcept]:
    """批量创建概念关联（优化版：批量提交）"""
    result = []
    for concept_data in concepts:
        # 先创建股票（如果不存在）
        stock_code = concept_data["stock_code"]
        stock_name = concept_data.get("stock_name", f"股票{stock_code}")
        create_stock(db, stock_code, stock_name)

        # 创建概念对象，但不立即提交
        concept = StockConcept(
            stock_code=stock_code,
            concept_name=concept_data["concept_name"],
            hype_logic=concept_data.get("hype_logic"),
            source=concept_data.get("source"),
            category=concept_data.get("category"),
            business_related=concept_data.get("business_related")
        )
        db.add(concept)
        result.append(concept)

    # 批量提交一次
    db.commit()

    # 刷新所有对象以获取生成的ID
    for concept in result:
        db.refresh(concept)

    return result


def get_stock_concepts(db: Session, stock_code: str) -> List[StockConcept]:
    """获取股票的所有概念"""
    return db.query(StockConcept).filter(
        StockConcept.stock_code == stock_code
    ).all()


def get_concept_stocks(db: Session, concept_name: str) -> List[Stock]:
    """获取包含某概念的所有股票"""
    return db.query(Stock).join(StockConcept).filter(
        StockConcept.concept_name == concept_name
    ).all()


def get_all_concepts(db: Session) -> List[StockConcept]:
    """获取所有概念"""
    return db.query(StockConcept).all()


# ==================== 操作逻辑操作 ====================
def create_operation(
    db: Session,
    stock_code: str,
    stock_name: str,
    raw_input: str,
    operation_logic: str = None,
    methodology: str = None
) -> Operation:
    """创建操作逻辑记录"""
    # 先创建或获取股票
    create_stock(db, stock_code, stock_name)

    # 创建操作逻辑记录
    operation = Operation(
        stock_code=stock_code,
        raw_input=raw_input,
        operation_logic=operation_logic,
        methodology=methodology
    )
    db.add(operation)
    db.commit()
    db.refresh(operation)
    return operation


def get_stock_operations(db: Session, stock_code: str) -> List[Operation]:
    """获取股票的所有操作逻辑"""
    return db.query(Operation).filter(
        Operation.stock_code == stock_code
    ).order_by(Operation.created_at.desc()).all()


def get_all_operations(db: Session) -> List[Operation]:
    """获取所有操作逻辑"""
    return db.query(Operation).all()


def delete_operation(db: Session, operation_id: int) -> bool:
    """删除操作逻辑"""
    operation = db.query(Operation).filter(Operation.id == operation_id).first()
    if operation:
        db.delete(operation)
        db.commit()
        return True
    return False


def update_operation(db: Session, operation_id: int, **kwargs) -> Optional[Operation]:
    """更新操作逻辑"""
    operation = db.query(Operation).filter(Operation.id == operation_id).first()
    if operation:
        if "raw_input" in kwargs:
            operation.raw_input = kwargs["raw_input"]
        db.commit()
        db.refresh(operation)
        return operation
    return None


# ==================== 统计查询 ====================
def get_database_stats(db: Session) -> dict:
    """获取数据库统计信息"""
    return {
        "total_stocks": db.query(Stock).count(),
        "total_fundamentals": db.query(Fundamental).count(),
        "total_concepts": db.query(StockConcept).count(),
        "total_operations": db.query(Operation).count(),
        "unique_concepts": len(db.query(StockConcept.concept_name).distinct().all())
    }


# ==================== 智能体提示词操作 ====================
def create_agent_prompt(
    db: Session,
    prompt_name: str,
    prompt_type: str,
    content: str,
    description: str = None,
    is_active: int = 1
) -> AgentPrompt:
    """创建智能体提示词"""
    prompt = AgentPrompt(
        prompt_name=prompt_name,
        prompt_type=prompt_type,
        content=content,
        description=description,
        is_active=is_active
    )
    db.add(prompt)
    db.commit()
    db.refresh(prompt)
    return prompt


def get_agent_prompt(db: Session, prompt_name: str) -> Optional[AgentPrompt]:
    """根据名称获取提示词"""
    return db.query(AgentPrompt).filter(
        AgentPrompt.prompt_name == prompt_name
    ).first()


def get_agent_prompt_by_type(db: Session, prompt_type: str) -> Optional[AgentPrompt]:
    """根据类型获取启用的提示词"""
    return db.query(AgentPrompt).filter(
        and_(AgentPrompt.prompt_type == prompt_type, AgentPrompt.is_active == 1)
    ).first()


def get_all_agent_prompts(db: Session) -> List[AgentPrompt]:
    """获取所有提示词"""
    return db.query(AgentPrompt).order_by(AgentPrompt.updated_at.desc()).all()


def update_agent_prompt(
    db: Session,
    prompt_id: int,
    content: str = None,
    description: str = None,
    is_active: int = None
) -> Optional[AgentPrompt]:
    """更新提示词"""
    prompt = db.query(AgentPrompt).filter(AgentPrompt.id == prompt_id).first()
    if prompt:
        if content is not None:
            prompt.content = content
        if description is not None:
            prompt.description = description
        if is_active is not None:
            prompt.is_active = is_active
        db.commit()
        db.refresh(prompt)
        return prompt
    return None


def delete_agent_prompt(db: Session, prompt_id: int) -> bool:
    """删除提示词"""
    prompt = db.query(AgentPrompt).filter(AgentPrompt.id == prompt_id).first()
    if prompt:
        db.delete(prompt)
        db.commit()
        return True
    return False


# ==================== 备忘录操作 ====================
def create_memo(
    db: Session,
    title: str,
    content: str,
    category: str = None,
    tags: str = None,
    is_pinned: int = 0,
    reminder_date: datetime = None
) -> Memo:
    """创建备忘录"""
    memo = Memo(
        title=title,
        content=content,
        category=category,
        tags=tags,
        is_pinned=is_pinned,
        reminder_date=reminder_date
    )
    db.add(memo)
    db.commit()
    db.refresh(memo)
    return memo


def get_all_memos(db: Session) -> List[Memo]:
    """获取所有备忘录（置顶在前）"""
    return db.query(Memo).order_by(Memo.is_pinned.desc(), Memo.updated_at.desc()).all()


def get_upcoming_reminders(db: Session, days: int = 7) -> List[Memo]:
    """获取即将到期的提醒备忘录"""
    from datetime import timedelta
    now = datetime.now()
    end_date = now + timedelta(days=days)
    return db.query(Memo).filter(
        and_(
            Memo.reminder_date.isnot(None),
            Memo.reminder_date >= now,
            Memo.reminder_date <= end_date
        )
    ).order_by(Memo.reminder_date.asc()).all()


def get_memo(db: Session, memo_id: int) -> Optional[Memo]:
    """获取单个备忘录"""
    return db.query(Memo).filter(Memo.id == memo_id).first()


def update_memo(
    db: Session,
    memo_id: int,
    title: str = None,
    content: str = None,
    category: str = None,
    tags: str = None,
    is_pinned: int = None,
    reminder_date: datetime = None
) -> Optional[Memo]:
    """更新备忘录"""
    memo = db.query(Memo).filter(Memo.id == memo_id).first()
    if memo:
        if title is not None:
            memo.title = title
        if content is not None:
            memo.content = content
        if category is not None:
            memo.category = category
        if tags is not None:
            memo.tags = tags
        if is_pinned is not None:
            memo.is_pinned = is_pinned
        if reminder_date is not None:
            memo.reminder_date = reminder_date
        db.commit()
        db.refresh(memo)
        return memo
    return None


def delete_memo(db: Session, memo_id: int) -> bool:
    """删除备忘录"""
    memo = db.query(Memo).filter(Memo.id == memo_id).first()
    if memo:
        db.delete(memo)
        db.commit()
        return True
    return False


def search_memos(db: Session, keyword: str) -> List[Memo]:
    """搜索备忘录"""
    return db.query(Memo).filter(
        (Memo.title.contains(keyword)) | (Memo.content.contains(keyword))
    ).order_by(Memo.is_pinned.desc(), Memo.updated_at.desc()).all()
