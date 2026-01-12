"""
简化版智能体对话服务 - 关联本地数据
"""
import json
import time
from typing import List, Dict, Optional
from sqlalchemy.orm import Session

from backend.database.sqlite_db import (
    get_all_operations, get_all_fundamentals, get_all_concepts, get_all_stocks, get_stock
)
from backend.services.ai_service import get_ai_service


class SimpleAgentService:
    """简化版智能体服务"""

    def __init__(self):
        self.ai_service = get_ai_service()
        # 上下文缓存
        self._context_cache = None
        self._context_cache_time = 0
        self._cache_ttl = 60  # 缓存60秒

    def chat(
        self,
        db: Session,
        query: str,
        history: List[Dict] = None
    ) -> Dict:
        """
        智能体对话 - 关联本地数据

        Args:
            db: 数据库会话
            query: 用户问题
            history: 对话历史

        Returns:
            AI回答
        """
        # 先尝试简单的本地查询
        local_answer = self._try_local_query(db, query)
        if local_answer:
            return {
                "answer": local_answer,
                "sources": ["本地数据"]
            }

        # 获取用户的所有数据作为上下文
        context_info = self._build_full_context(db)

        # 打印上下文到控制台（调试用）
        print("=" * 50)
        print("【智能体上下文】")
        print(context_info[:1000])  # 只打印前1000字符
        print("=" * 50)

        # 构建对话历史字符串
        history_text = self._format_history(history or [])

        # 构建完整的提示词（传入db以支持从数据库加载提示词）
        prompt = self._build_prompt(query, context_info, history_text, db)

        # 调用AI生成回答
        answer = self.ai_service.call_qwen(prompt)

        # 检查是否是AI服务错误
        if answer.startswith("抱歉，AI服务调用失败") or answer.startswith("抱歉，AI服务调用异常"):
            # AI不可用，尝试从上下文中查找相关信息
            print(f"[WARN] AI service unavailable, trying local data")

            # 再次尝试查找用户询问的股票
            all_stocks = {s.stock_code: s.stock_name for s in get_all_stocks(db)}
            fundamentals = get_all_fundamentals(db)

            for code, name in all_stocks.items():
                if (code and code in query) or (name and name in query):
                    fundamental = next((f for f in fundamentals if f.stock_code == code), None)
                    if fundamental and fundamental.raw_input:
                        return {
                            "answer": f"[STOCK] **{name} ({code})**\n\n[INFO] **基本面研究**：\n{fundamental.raw_input}\n\n[NOTE] AI服务暂时不可用，无法访问同花顺获取实时数据。以上信息来自您录入的资料。",
                            "sources": ["本地数据"],
                            "error": False
                        }

            return {
                "answer": f"[WARN] AI服务暂时不可用，无法回答问题。\n\n{answer}\n\n[TIP] **建议**：\n1. 检查通义千问API账户余额：https://dashscope.console.aliyun.com/\n2. 确认API密钥配置正确\n3. 充值后重试\n\n[TIP] 您也可以尝试：\n- 在「基本面管理」标签页输入股票代码查询\n- 查看已录入的股票列表：`有哪些股票`",
                "sources": [],
                "error": True
            }

        return {
            "answer": answer,
            "sources": []
        }

    def _try_local_query(self, db: Session, query: str) -> str:
        """尝试使用本地数据回答简单查询"""
        query_lower = query.lower()

        # 获取所有数据
        all_stocks = {s.stock_code: s.stock_name for s in get_all_stocks(db)}
        fundamentals = get_all_fundamentals(db)
        concepts = get_all_concepts(db)
        operations = get_all_operations(db)

        # 查询股票列表
        if any(keyword in query_lower for keyword in ["股票", "有几只", "多少只", "列表", "所有股票"]):
            if all_stocks:
                stock_list = "\n".join([f"• {code} ({name})" for code, name in all_stocks.items()])
                return f"📊 **已录入的股票列表**（共{len(all_stocks)}只）：\n\n{stock_list}"

        # 查询基本面数量
        if any(keyword in query_lower for keyword in ["基本面", "研究记录", "几条"]):
            count = len(fundamentals)
            return f"📝 目前有 **{count} 条**基本面研究记录。在「📊 基本面管理」标签页中输入股票代码查询详情。"

        # 查询概念数量
        if any(keyword in query_lower for keyword in ["概念", "标签"]):
            unique_concepts = len(set(c.concept_name for c in concepts))
            total_relations = len(concepts)
            return f"🏷️ 目前有 **{unique_concepts} 个**不同的概念标签，共 **{total_relations} 条**股票-概念关联。在「🏷️ 概念管理」标签页中查看详情。"

        # 查询操作记录数量
        if any(keyword in query_lower for keyword in ["操作记录", "操作逻辑", "买卖", "交易"]):
            count = len(operations)
            return f"📈 目前有 **{count} 条**操作记录。在「📈 操作逻辑」标签页中查看详情。"

        # 查询特定股票（支持模糊匹配）
        matched_stock = None
        query_stripped = query.strip()

        print(f"[SEARCH] Starting local query matching: '{query_stripped}' (length: {len(query_stripped)})")
        print(f"[INFO] Available stocks: {len(all_stocks)}")

        for code, name in all_stocks.items():
            # 尝试多种匹配方式
            # 1. 精确匹配代码或名称
            if (code and code in query_stripped) or (name and name in query_stripped):
                matched_stock = (code, name)
                print(f"[OK] Exact match: {code} - {name}")
                break

            # 2. 忽略大小写匹配（主要用于英文名称）
            if (code and code.lower() in query_lower) or (name and name.lower() in query_lower):
                matched_stock = (code, name)
                print(f"[OK] Case-insensitive match: {code} - {name}")
                break

        if not matched_stock:
            print(f"[ERROR] No match found, query: '{query_stripped}'")

        if matched_stock:
            code, name = matched_stock
            print(f"[OK] Final match: {code} - {name}, query: {query}")
            # 查询该股票的基本面
            fundamental = next((f for f in fundamentals if f.stock_code == code), None)
            # 查询该股票的概念
            stock_concepts = [c.concept_name for c in concepts if c.stock_code == code]
            # 查询该股票的操作记录
            stock_ops = [o for o in operations if o.stock_code == code]

            result_parts = [f"[STOCK] **{name} ({code})**"]

            # 检查用户是否在询问基本面详情
            fundamental_keywords = ["基本面", "研究", "分析", "核心技术", "行业地位", "战略", "估值", "详细", "具体情况", "怎么样"]
            asking_details = any(kw in query_lower for kw in fundamental_keywords)

            if fundamental:
                if fundamental.raw_input:
                    if asking_details or len(fundamental.raw_input) <= 500:
                        # 用户询问详情或内容较短，显示完整内容
                        result_parts.append(f"\n[INFO] **基本面研究**：\n{fundamental.raw_input}")
                    else:
                        # 只显示预览
                        preview = fundamental.raw_input[:200] + "..." if len(fundamental.raw_input) > 200 else fundamental.raw_input
                        result_parts.append(f"\n[INFO] **基本面研究**：\n{preview}")
                        result_parts.append("\n[TIP] 查看完整内容请在「基本面管理」标签页中输入股票代码")

                # 显示结构化字段（如果有）
                if fundamental.core_technology:
                    result_parts.append(f"\n\n[TECH] **核心技术**：{fundamental.core_technology}")
                if fundamental.industry_position:
                    result_parts.append(f"\n[INDUSTRY] **行业地位**：{fundamental.industry_position}")
                if fundamental.future_strategy:
                    result_parts.append(f"\n[STRATEGY] **未来战略**：{fundamental.future_strategy}")
                if fundamental.valuation:
                    result_parts.append(f"\n[VALUE] **估值信息**：{fundamental.valuation}")
            else:
                result_parts.append("\n[INFO] **基本面研究**：暂未录入")

            if stock_concepts:
                result_parts.append(f"\n[CONCEPT] **关联概念**：{', '.join(stock_concepts)}")

            if stock_ops:
                result_parts.append(f"\n[OPERATION] **操作记录**：{len(stock_ops)} 条")
                # 如果用户询问操作逻辑，显示第一条
                if any(kw in query_lower for kw in ["操作", "买卖", "交易", "逻辑"]) and stock_ops[0].operation_logic:
                    result_parts.append(f"操作逻辑：{stock_ops[0].operation_logic[:200]}...")

            return "\n".join(result_parts)

        # 如果没有匹配的本地查询，返回None让AI处理
        return None

    def _build_full_context(self, db: Session) -> str:
        """构建完整的上下文信息（包含基本面、概念、操作逻辑）- 带缓存"""
        # 检查缓存
        current_time = time.time()
        if (self._context_cache is not None and
            current_time - self._context_cache_time < self._cache_ttl):
            return self._context_cache

        # 缓存失效或不存在，重新构建
        context_parts = []

        # 获取所有股票（用于关联股票名称）
        all_stocks = {s.stock_code: s.stock_name for s in get_all_stocks(db)}

        # 1. 获取股票列表
        if all_stocks:
            stock_list = ", ".join([f"{code}({name})" for code, name in all_stocks.items()])
            context_parts.append(f"【用户已录入的股票】共{len(all_stocks)}只：\n{stock_list}\n")

        # 2. 获取基本面信息
        fundamentals = get_all_fundamentals(db)
        if fundamentals:
            context_parts.append(f"\n【基本面分析记录】共{len(fundamentals)}条：")
            for f in fundamentals:
                stock_name = all_stocks.get(f.stock_code, "")
                parts = [f"股票代码: {f.stock_code}"]
                if stock_name:
                    parts.append(f"股票名称: {stock_name}")
                if f.core_technology:
                    parts.append(f"核心技术: {f.core_technology}")
                if f.industry_position:
                    parts.append(f"行业地位: {f.industry_position}")
                if f.future_strategy:
                    parts.append(f"未来战略: {f.future_strategy}")
                context_parts.append(" | ".join(parts))

        # 3. 获取概念信息（重点改进）
        concepts = get_all_concepts(db)
        if concepts:
            # 按概念分组
            concept_groups = {}
            for c in concepts:
                concept_name = c.concept_name
                stock_code = c.stock_code
                stock_name = all_stocks.get(stock_code, "")

                if concept_name not in concept_groups:
                    concept_groups[concept_name] = []

                # 格式：股票代码(股票名称)
                if stock_name:
                    concept_groups[concept_name].append(f"{stock_code}({stock_name})")
                else:
                    concept_groups[concept_name].append(stock_code)

            context_parts.append(f"\n【概念标签记录】共{len(concept_groups)}个概念：")
            for concept_name, stock_list in concept_groups.items():
                context_parts.append(f"- {concept_name}: {', '.join(stock_list)}")

        # 4. 获取操作逻辑
        operations = get_all_operations(db)
        if operations:
            context_parts.append(f"\n【操作逻辑记录】共{len(operations)}条：")
            for op in operations:
                stock_name = all_stocks.get(op.stock_code, "")
                parts = [f"股票: {op.stock_code}"]
                if stock_name:
                    parts.append(f"名称: {stock_name}")
                if op.operation_logic:
                    parts.append(f"操作逻辑: {op.operation_logic}")
                if op.methodology:
                    parts.append(f"方法论: {op.methodology}")
                context_parts.append(" | ".join(parts))

        if not context_parts:
            return "用户暂无任何投资资料记录。"

        # 构建上下文
        context = "\n".join(context_parts)

        # 更新缓存
        self._context_cache = context
        self._context_cache_time = current_time

        return context

    def clear_context_cache(self):
        """清除上下文缓存"""
        self._context_cache = None
        self._context_cache_time = 0

    def _format_history(self, history: List) -> str:
        """格式化对话历史"""
        if not history:
            return "这是对话的开始。"

        # 只取最近5轮对话
        recent_history = history[-10:]
        history_parts = ["\n【最近对话】"]

        for msg in recent_history:
            # 处理 Pydantic 对象或字典
            if hasattr(msg, 'dict'):
                msg_dict = msg.dict()
            elif hasattr(msg, 'model_dump'):
                msg_dict = msg.model_dump()
            elif isinstance(msg, dict):
                msg_dict = msg
            else:
                msg_dict = {"role": "user", "content": str(msg)}

            role = msg_dict.get("role", "user")
            role_text = "用户" if role == "user" else "AI"
            content = msg_dict.get("content", "")[:300]
            history_parts.append(f"{role_text}: {content}")

        return "\n".join(history_parts)

    def _build_prompt(self, query: str, context: str, history: str, db: Session = None) -> str:
        """构建完整的提示词"""
        # 尝试从数据库加载提示词
        if db:
            from backend.database.sqlite_db import get_agent_prompt_by_type
            db_prompt = get_agent_prompt_by_type(db, "chat")
            if db_prompt and db_prompt.content:
                # 使用数据库中的提示词，替换变量
                prompt = db_prompt.content
                prompt = prompt.replace("{context}", context)
                prompt = prompt.replace("{query}", query)
                prompt = prompt.replace("{history}", history)
                return prompt

        # 默认提示词
        prompt = f"""你是一个专业的股票投资助手，具备联网能力，可以访问同花顺官网获取实时数据。

【数据使用优先级】

**第一步：检索本地资料**
{context}

**第二步：访问同花顺获取实时数据**
当用户询问以下信息时，请访问同花顺官网获取最新数据：

1. **个股实时行情**
   网址: http://stockpage.10jqka.com.cn/{{股票代码}}/
   数据: 股价、总市值、流通市值、市盈率、市净率

2. **财务数据**
   网址: http://stockpage.10jqka.com.cn/{{股票代码}}/finance/
   数据: 最新季报、营收、净利润、每股收益、ROE

3. **资金流向**
   网址: http://stockpage.10jqka.com.cn/{{股票代码}}/funds/
   数据: 主力资金流入/流出、北向资金动向

4. **市场排名**
   网址: https://data.10jqka.com.cn/market/
   数据: 涨跌幅榜、概念板块排行

**第三步：综合回答**
- 优先使用本地资料（用户已录入的基本面、概念标签、操作逻辑）
- 对于本地没有的实时数据，访问同花顺获取并引用
- 回答格式："根据同花顺最新数据，..."
- 如果是本地数据，说明："根据您录入的资料，..."

【用户问题】{query}

{history}

请按以上流程和要求回答问题。"""
        return prompt

    def summarize_methodology(self, db: Session) -> Dict:
        """总结用户的方法论"""
        operations = get_all_operations(db)

        if not operations:
            return {
                "summary": "暂无操作记录，请添加股票操作逻辑后生成总结。",
                "stock_count": 0,
                "operation_count": 0,
                "concept_count": 0
            }

        # 构建操作记录文本
        operations_text = ""
        for op in operations[:20]:
            operations_text += f"\n【{op.stock_code}】\n"
            if op.operation_logic:
                operations_text += f"操作逻辑: {op.operation_logic}\n"
            if op.methodology:
                operations_text += f"方法论: {op.methodology}\n"

        # 获取统计信息
        from backend.database.sqlite_db import get_database_stats
        stats = get_database_stats(db)

        # 构建总结提示词
        prompt = f"""请总结以下股票操作记录中体现的投资方法论：

{operations_text}

请从以下角度总结：
1. 选股思路和偏好
2. 买卖时机把握
3. 风险控制策略
4. 整体投资理念

请用简洁的语言概括，帮助用户理解自己的投资风格。"""

        summary = self.ai_service.call_qwen(prompt)

        return {
            "summary": summary,
            "stock_count": stats["total_stocks"],
            "operation_count": stats["total_operations"],
            "concept_count": stats["unique_concepts"]
        }


# 全局服务实例
_simple_agent_service = None


def get_simple_agent_service() -> SimpleAgentService:
    """获取简化版智能体服务实例"""
    global _simple_agent_service
    if _simple_agent_service is None:
        _simple_agent_service = SimpleAgentService()
    return _simple_agent_service
