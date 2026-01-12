"""
FastAPI主入口文件
"""
import os
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import List

from backend.config import settings
from backend.utils.rate_limiter import rate_limit_middleware
from backend.utils.error_handlers import setup_error_handlers
from backend.database.sqlite_db import (
    init_db, get_db, get_database_stats,
    get_all_stocks, get_stock, get_fundamental, get_stock_concepts, get_stock_operations,
    search_fundamental
)
from backend.database.vector_db import get_vector_store
from backend.services.fundamental import get_fundamental_service
from backend.services.concept import get_concept_service
from backend.services.operation import get_operation_service
from backend.services.agent import get_agent_service
from backend.services.table_parser import get_table_parser_service
from backend.models.schemas import (
    FundamentalCreate, FundamentalResponse,
    ConceptCreate, ConceptBatchCreate, ConceptResponse, TableUploadResponse,
    OperationCreate, OperationResponse,
    ChatRequest, ChatResponse, MethodologySummary,
    ApiResponse
)
from backend.models.stock import StockConcept


# 创建FastAPI应用
app = FastAPI(
    title="AI股票智能体API",
    description="基于通义千问的股票投资智能助手",
    version="1.0.0"
)

# 设置全局异常处理器
setup_error_handlers(app)

# 配置CORS - 只允许本地开发环境
allowed_origins = [
    "http://localhost:8501",
    "http://127.0.0.1:8501",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)


# 添加速率限制中间件
@app.middleware("http")
async def rate_limit(request: Request, call_next):
    """应用速率限制"""
    return await rate_limit_middleware(request, call_next)


# ==================== 启动事件 ====================
@app.on_event("startup")
def startup_event():
    """应用启动时初始化"""
    # 初始化数据库
    init_db()
    print("AI股票智能体系统启动成功!")


# ==================== 健康检查 ====================
@app.get("/")
def root():
    """根路径"""
    return {
        "message": "AI股票智能体API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
def health():
    """健康检查"""
    return {"status": "healthy"}


@app.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    """获取系统统计信息"""
    stats = get_database_stats(db)
    return stats


@app.get("/api/stocks")
def get_all_stocks_list(db: Session = Depends(get_db)):
    """获取所有股票列表"""
    stocks = get_all_stocks(db)
    return [
        {
            "stock_code": s.stock_code,
            "stock_name": s.stock_name
        }
        for s in stocks
    ]


@app.get("/api/concepts/list")
def get_all_concepts_list(db: Session = Depends(get_db)):
    """获取所有概念列表（去重）"""
    concepts = db.query(StockConcept.concept_name).distinct().all()
    return [
        {"concept_name": c[0]}
        for c in concepts
    ]


# ==================== 基本面接口 ====================
@app.post("/api/fundamental/add", response_model=FundamentalResponse)
def add_fundamental(
    data: FundamentalCreate,
    db: Session = Depends(get_db)
):
    """添加基本面信息"""
    try:
        service = get_fundamental_service()
        result = service.process_fundamental(
            db=db,
            stock_code=data.stock_code,
            raw_input=data.raw_input,
            stock_name=data.stock_name
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/fundamental/search")
def search_fundamental_info(
    keyword: str,
    db: Session = Depends(get_db)
):
    """通过股票代码或名称搜索基本面信息"""
    print(f"=== DEBUG: keyword={keyword}, type={type(keyword)}, len={len(keyword) if keyword else 0}")
    result = search_fundamental(db, keyword)
    print(f"=== DEBUG: result={result}")
    if not result:
        raise HTTPException(status_code=404, detail="未找到匹配的基本面信息")
    return result


@app.get("/api/fundamental/{stock_code}", response_model=FundamentalResponse)
def get_fundamental_info(
    stock_code: str,
    db: Session = Depends(get_db)
):
    """获取股票基本面信息"""
    service = get_fundamental_service()
    result = service.get_fundamental_info(db, stock_code)
    if not result:
        raise HTTPException(status_code=404, detail="基本面信息不存在")
    return result


@app.get("/api/fundamental")
def list_fundamentals(db: Session = Depends(get_db)):
    """获取所有基本面信息"""
    from backend.models.stock import Fundamental, Stock

    # 通过 JOIN 查询获取股票名称
    results = db.query(
        Fundamental.id,
        Fundamental.stock_code,
        Stock.stock_name,
        Fundamental.created_at
    ).join(
        Stock, Fundamental.stock_code == Stock.stock_code
    ).order_by(
        Fundamental.created_at.desc()
    ).all()

    return [
        {
            "id": r.id,
            "stock_code": r.stock_code,
            "stock_name": r.stock_name,
            "created_at": r.created_at.isoformat()
        }
        for r in results
    ]


@app.put("/api/fundamental/{stock_code}")
def update_fundamental(
    stock_code: str,
    stock_name: str = None,
    raw_input: str = None,
    db: Session = Depends(get_db)
):
    """更新股票基本面信息"""
    from backend.models.stock import Fundamental, Stock

    fundamental = db.query(Fundamental).filter(Fundamental.stock_code == stock_code).first()
    if not fundamental:
        raise HTTPException(status_code=404, detail="基本面信息不存在")

    try:
        if stock_name is not None:
            # 同时更新 Stock 表中的名称
            stock = db.query(Stock).filter(Stock.stock_code == stock_code).first()
            if stock:
                stock.stock_name = stock_name
            fundamental.stock_name = stock_name
        if raw_input is not None:
            fundamental.raw_input = raw_input

        db.commit()
        db.refresh(fundamental)

        return {
            "success": True,
            "message": "更新成功",
            "stock_code": fundamental.stock_code
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/fundamental/{stock_code}")
def delete_fundamental(
    stock_code: str,
    db: Session = Depends(get_db)
):
    """删除股票基本面信息"""
    from backend.models.stock import Fundamental

    fundamental = db.query(Fundamental).filter(Fundamental.stock_code == stock_code).first()
    if not fundamental:
        raise HTTPException(status_code=404, detail="基本面信息不存在")

    try:
        db.delete(fundamental)
        db.commit()
        return {
            "success": True,
            "message": "删除成功"
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 概念接口 ====================
@app.post("/api/concept/upload")
async def upload_concept_table(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """上传概念表格文件并批量保存"""
    try:
        # 读取文件内容
        file_content = await file.read()

        # 解析表格
        parser = get_table_parser_service()
        parse_result = parser.parse_table_file(file_content, file.filename)

        if not parse_result["success"]:
            return {
                "success": False,
                "message": parse_result["message"],
                "parsed_count": 0,
                "saved_count": 0
            }

        # 批量添加概念
        if parse_result["concepts"]:
            concept_service = get_concept_service()
            batch_result = concept_service.batch_add_concepts(
                db=db,
                concepts_data=parse_result["concepts"]
            )

            return {
                "success": True,
                "message": f"成功解析 {batch_result['success_count']} 条，保存 {batch_result['success_count']} 条概念关联",
                "parsed_count": batch_result["total"],
                "saved_count": batch_result["success_count"],
                "error_count": batch_result["error_count"],
                "concepts": parse_result["concepts"],
                "errors": batch_result.get("errors", [])
            }

        return parse_result

    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"Error uploading concept table: {error_detail}")
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")


@app.post("/api/concept/add", response_model=ConceptResponse)
def add_concept(
    data: ConceptCreate,
    db: Session = Depends(get_db)
):
    """手动添加概念"""
    try:
        service = get_concept_service()
        result = service.add_concept(
            db=db,
            stock_code=data.stock_code,
            concept_name=data.concept_name,
            hype_logic=data.hype_logic,
            source=data.source
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/concept/stocks/{concept_name}")
def get_concept_stocks_api(
    concept_name: str,
    db: Session = Depends(get_db)
):
    """获取某概念下的所有股票及其详细信息"""
    service = get_concept_service()
    return service.get_concept_stocks_info(db, concept_name)


@app.get("/api/concept/{stock_code}")
def get_stock_concepts_api(
    stock_code: str,
    db: Session = Depends(get_db)
):
    """获取股票的所有概念"""
    service = get_concept_service()
    concepts = service.get_stock_concepts_info(db, stock_code)
    return {"stock_code": stock_code, "concepts": concepts}


@app.get("/api/concept")
def list_all_concepts(db: Session = Depends(get_db)):
    """获取所有概念（按概念分组）"""
    service = get_concept_service()
    concepts = service.get_all_concepts(db)
    return {"concepts": concepts}


@app.get("/api/concept/detail/{concept_id}")
def get_concept_detail(
    concept_id: int,
    db: Session = Depends(get_db)
):
    """获取单个概念详情"""
    try:
        service = get_concept_service()
        result = service.get_concept_by_id(db, concept_id)
        if not result.get("success"):
            raise HTTPException(status_code=404, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/concept/update/{concept_id}")
def update_concept_api(
    concept_id: int,
    category: str = None,
    business_related: str = None,
    hype_logic: str = None,
    source: str = None,
    db: Session = Depends(get_db)
):
    """更新概念信息"""
    try:
        service = get_concept_service()
        result = service.update_concept(
            db=db,
            concept_id=concept_id,
            category=category,
            business_related=business_related,
            hype_logic=hype_logic,
            source=source
        )
        if not result.get("success"):
            raise HTTPException(status_code=404, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/concept/delete/{concept_id}")
def delete_concept_api(
    concept_id: int,
    db: Session = Depends(get_db)
):
    """删除概念"""
    try:
        service = get_concept_service()
        result = service.delete_concept(db, concept_id)
        if not result.get("success"):
            raise HTTPException(status_code=404, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 操作逻辑接口 ====================
@app.post("/api/operation/add", response_model=OperationResponse)
def add_operation(
    data: OperationCreate,
    db: Session = Depends(get_db)
):
    """添加操作逻辑"""
    try:
        service = get_operation_service()
        result = service.add_operation(
            db=db,
            stock_code=data.stock_code,
            stock_name=data.stock_name,
            raw_input=data.raw_input
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/operation/{stock_code}")
def get_stock_operations_api(
    stock_code: str,
    db: Session = Depends(get_db)
):
    """获取股票的操作逻辑"""
    service = get_operation_service()
    operations = service.get_stock_operations_info(db, stock_code)
    return {"stock_code": stock_code, "operations": operations}


@app.delete("/api/operation/{operation_id}")
def delete_operation_api(
    operation_id: int,
    db: Session = Depends(get_db)
):
    """删除操作逻辑"""
    from backend.database.sqlite_db import delete_operation
    try:
        success = delete_operation(db, operation_id)
        if success:
            return {"success": True, "message": "删除成功"}
        else:
            raise HTTPException(status_code=404, detail="操作逻辑不存在")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/operation/{operation_id}")
def update_operation_api(
    operation_id: int,
    stock_code: str = None,
    stock_name: str = None,
    raw_input: str = None,
    db: Session = Depends(get_db)
):
    """更新操作逻辑"""
    from backend.database.sqlite_db import update_operation, create_stock
    from backend.models.stock import Operation
    try:
        # 更新操作逻辑
        operation = update_operation(db, operation_id, raw_input=raw_input)

        # 如果提供了新的股票代码或名称，也需要更新 Stock 表
        if stock_code or stock_name:
            # 获取当前操作记录
            op = db.query(Operation).filter(Operation.id == operation_id).first()
            if op:
                new_code = stock_code if stock_code else op.stock_code
                # 如果没有提供新名称，使用当前股票的名称
                if not stock_name:
                    from backend.database.sqlite_db import get_stock
                    stock = get_stock(db, op.stock_code)
                    stock_name = stock.stock_name if stock else ""

                # 创建或更新股票记录
                create_stock(db, new_code, stock_name)

                # 如果股票代码改变了，更新操作记录
                if stock_code and stock_code != op.stock_code:
                    op.stock_code = stock_code
                    db.commit()

        if not operation:
            raise HTTPException(status_code=404, detail="操作逻辑不存在")

        return {
            "success": True,
            "message": "更新成功",
            "operation": {
                "id": operation.id,
                "stock_code": operation.stock_code,
                "raw_input": operation.raw_input,
                "created_at": operation.created_at.isoformat()
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/operations/stocks")
def get_operation_stocks(db: Session = Depends(get_db)):
    """获取所有有操作逻辑的股票列表"""
    from backend.models.stock import Operation, Stock

    # 使用 LEFT JOIN 确保所有操作记录都能显示
    results = db.query(
        Operation.stock_code,
        Stock.stock_name
    ).outerjoin(
        Stock, Operation.stock_code == Stock.stock_code
    ).distinct().all()

    # 获取去重后的股票列表，优先使用股票名称
    stock_dict = {}
    for r in results:
        code = r.stock_code
        name = r.stock_name if r.stock_name else f"股票{code}"
        if code not in stock_dict:
            stock_dict[code] = {"stock_code": code, "stock_name": name}

    return {
        "stocks": list(stock_dict.values())
    }


# ==================== 智能体接口 ====================
@app.post("/api/agent/chat", response_model=ChatResponse)
def chat_with_agent(
    data: ChatRequest,
    db: Session = Depends(get_db)
):
    """智能体对话"""
    try:
        from backend.services.agent_simple import get_simple_agent_service
        service = get_simple_agent_service()
        result = service.chat(
            db=db,
            query=data.query,
            history=data.history
        )
        return result
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"对话错误: {error_detail}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/agent/summary", response_model=MethodologySummary)
def get_methodology_summary(db: Session = Depends(get_db)):
    """获取方法论总结"""
    try:
        from backend.services.agent_simple import get_simple_agent_service
        service = get_simple_agent_service()
        result = service.summarize_methodology(db)
        return result
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"总结错误: {error_detail}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/agent/stock/{stock_code}")
def get_stock_full_info(
    stock_code: str,
    db: Session = Depends(get_db)
):
    """获取股票完整信息"""
    service = get_agent_service()
    result = service.get_stock_full_info(db, stock_code)
    return result


# ==================== 智能体提示词管理接口 ====================
@app.post("/api/agent/prompts")
def create_prompt(
    prompt_name: str,
    prompt_type: str,
    content: str,
    description: str = None,
    is_active: int = 1,
    db: Session = Depends(get_db)
):
    """创建智能体提示词"""
    from backend.database.sqlite_db import create_agent_prompt
    try:
        prompt = create_agent_prompt(
            db=db,
            prompt_name=prompt_name,
            prompt_type=prompt_type,
            content=content,
            description=description,
            is_active=is_active
        )
        return {
            "success": True,
            "id": prompt.id,
            "prompt_name": prompt.prompt_name,
            "prompt_type": prompt.prompt_type,
            "message": "提示词创建成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/agent/prompts")
def get_all_prompts(db: Session = Depends(get_db)):
    """获取所有提示词"""
    from backend.database.sqlite_db import get_all_agent_prompts
    prompts = get_all_agent_prompts(db)
    return {
        "prompts": [
            {
                "id": p.id,
                "prompt_name": p.prompt_name,
                "prompt_type": p.prompt_type,
                "description": p.description,
                "content": p.content[:200] + "..." if p.content and len(p.content) > 200 else p.content,
                "is_active": p.is_active,
                "created_at": p.created_at.isoformat(),
                "updated_at": p.updated_at.isoformat()
            }
            for p in prompts
        ]
    }


@app.get("/api/agent/prompts/{prompt_id}")
def get_prompt_detail(
    prompt_id: int,
    db: Session = Depends(get_db)
):
    """获取提示词详情"""
    from backend.database.sqlite_db import get_agent_prompt
    # 暂时通过ID查询，需要修改sqlite_db添加get_agent_prompt_by_id
    from backend.models.stock import AgentPrompt
    prompt = db.query(AgentPrompt).filter(AgentPrompt.id == prompt_id).first()
    if not prompt:
        raise HTTPException(status_code=404, detail="提示词不存在")
    return {
        "id": prompt.id,
        "prompt_name": prompt.prompt_name,
        "prompt_type": prompt.prompt_type,
        "description": prompt.description,
        "content": prompt.content,
        "is_active": prompt.is_active,
        "created_at": prompt.created_at.isoformat(),
        "updated_at": prompt.updated_at.isoformat()
    }


@app.put("/api/agent/prompts/{prompt_id}")
def update_prompt(
    prompt_id: int,
    content: str = None,
    description: str = None,
    is_active: int = None,
    db: Session = Depends(get_db)
):
    """更新提示词"""
    from backend.database.sqlite_db import update_agent_prompt
    try:
        prompt = update_agent_prompt(
            db=db,
            prompt_id=prompt_id,
            content=content,
            description=description,
            is_active=is_active
        )
        if prompt:
            return {
                "success": True,
                "message": "更新成功",
                "id": prompt.id
            }
        else:
            raise HTTPException(status_code=404, detail="提示词不存在")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/agent/prompts/{prompt_id}")
def delete_prompt(
    prompt_id: int,
    db: Session = Depends(get_db)
):
    """删除提示词"""
    from backend.database.sqlite_db import delete_agent_prompt
    try:
        success = delete_agent_prompt(db, prompt_id)
        if success:
            return {"success": True, "message": "删除成功"}
        else:
            raise HTTPException(status_code=404, detail="提示词不存在")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 备忘录管理接口 ====================
@app.post("/api/memos")
def create_memo(
    title: str,
    content: str,
    category: str = None,
    tags: str = None,
    is_pinned: int = 0,
    reminder_date: str = None,
    db: Session = Depends(get_db)
):
    """创建备忘录"""
    from backend.database.sqlite_db import create_memo
    from datetime import datetime
    try:
        rd = None
        if reminder_date:
            rd = datetime.fromisoformat(reminder_date.replace('Z', '+00:00'))

        memo = create_memo(
            db=db,
            title=title,
            content=content,
            category=category,
            tags=tags,
            is_pinned=is_pinned,
            reminder_date=rd
        )
        return {
            "success": True,
            "id": memo.id,
            "title": memo.title,
            "message": "创建成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/memos")
def get_all_memos(db: Session = Depends(get_db)):
    """获取所有备忘录"""
    from backend.database.sqlite_db import get_all_memos
    memos = get_all_memos(db)
    return {
        "memos": [
            {
                "id": m.id,
                "title": m.title,
                "content": m.content,
                "category": m.category,
                "tags": m.tags,
                "is_pinned": m.is_pinned,
                "reminder_date": m.reminder_date.isoformat() if m.reminder_date else None,
                "created_at": m.created_at.isoformat(),
                "updated_at": m.updated_at.isoformat()
            }
            for m in memos
        ]
    }


@app.get("/api/memos/{memo_id}")
def get_memo_detail(
    memo_id: int,
    db: Session = Depends(get_db)
):
    """获取备忘录详情"""
    from backend.database.sqlite_db import get_memo
    memo = get_memo(db, memo_id)
    if not memo:
        raise HTTPException(status_code=404, detail="备忘录不存在")
    return {
        "id": memo.id,
        "title": memo.title,
        "content": memo.content,
        "category": memo.category,
        "tags": memo.tags,
        "is_pinned": memo.is_pinned,
        "reminder_date": memo.reminder_date.isoformat() if memo.reminder_date else None,
        "created_at": memo.created_at.isoformat(),
        "updated_at": memo.updated_at.isoformat()
    }


@app.put("/api/memos/{memo_id}")
def update_memo(
    memo_id: int,
    title: str = None,
    content: str = None,
    category: str = None,
    tags: str = None,
    is_pinned: int = None,
    reminder_date: str = None,
    db: Session = Depends(get_db)
):
    """更新备忘录"""
    from backend.database.sqlite_db import update_memo
    from datetime import datetime
    try:
        rd = None
        if reminder_date:
            rd = datetime.fromisoformat(reminder_date.replace('Z', '+00:00'))

        memo = update_memo(
            db=db,
            memo_id=memo_id,
            title=title,
            content=content,
            category=category,
            tags=tags,
            is_pinned=is_pinned,
            reminder_date=rd
        )
        if memo:
            return {
                "success": True,
                "message": "更新成功"
            }
        else:
            raise HTTPException(status_code=404, detail="备忘录不存在")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/memos/{memo_id}")
def delete_memo(
    memo_id: int,
    db: Session = Depends(get_db)
):
    """删除备忘录"""
    from backend.database.sqlite_db import delete_memo
    try:
        success = delete_memo(db, memo_id)
        if success:
            return {"success": True, "message": "删除成功"}
        else:
            raise HTTPException(status_code=404, detail="备忘录不存在")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/memos/search/{keyword}")
def search_memos(
    keyword: str,
    db: Session = Depends(get_db)
):
    """搜索备忘录"""
    from backend.database.sqlite_db import search_memos
    memos = search_memos(db, keyword)
    return {
        "memos": [
            {
                "id": m.id,
                "title": m.title,
                "content": m.content,
                "category": m.category,
                "tags": m.tags,
                "is_pinned": m.is_pinned,
                "created_at": m.created_at.isoformat(),
                "updated_at": m.updated_at.isoformat()
            }
            for m in memos
        ]
    }


@app.get("/api/memos/reminders/upcoming")
def get_upcoming_reminders(
    days: int = 7,
    db: Session = Depends(get_db)
):
    """获取即将到期的提醒备忘录"""
    from backend.database.sqlite_db import get_upcoming_reminders
    from datetime import datetime
    try:
        reminders = get_upcoming_reminders(db, days)
        now = datetime.now()
        return {
            "reminders": [
                {
                    "id": r.id,
                    "title": r.title,
                    "content": r.content,
                    "reminder_date": r.reminder_date.isoformat(),
                    "days_until": (r.reminder_date - now).days,
                    "is_today": r.reminder_date.date() == now.date() if r.reminder_date else False
                }
                for r in reminders
            ],
            "count": len(reminders)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/memos/{memo_id}/ai-enhance")
def ai_enhance_memo(
    memo_id: int,
    action: str,  # summarize, optimize, expand, translate
    db: Session = Depends(get_db)
):
    """AI辅助处理备忘录"""
    from backend.database.sqlite_db import get_memo
    from backend.services.ai_service import get_ai_service
    memo = get_memo(db, memo_id)
    if not memo:
        raise HTTPException(status_code=404, detail="备忘录不存在")

    ai_service = get_ai_service()

    # 根据不同的action构建不同的提示词
    prompts = {
        "summarize": f"请总结以下内容，提炼要点：\n\n{memo.content}",
        "optimize": f"请优化以下内容的表达，使其更清晰、更专业：\n\n{memo.content}",
        "expand": f"请对以下内容进行扩展和补充，使其更加详细完整：\n\n{memo.content}",
        "polish": f"请润色以下内容，改善语言表达和逻辑结构：\n\n{memo.content}"
    }

    prompt = prompts.get(action, f"请处理以下内容：\n\n{memo.content}")

    try:
        result = ai_service.call_qwen(prompt)
        return {
            "success": True,
            "original_content": memo.content,
            "enhanced_content": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI处理失败: {str(e)}")


# ==================== 运行服务器 ====================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=settings.backend_port,
        reload=True
    )

