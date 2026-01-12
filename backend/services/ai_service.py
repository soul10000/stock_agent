"""
通义千问AI服务模块
"""
import json
import os
from typing import List, Dict, Optional
import dashscope
from dashscope import Generation

from backend.config import settings


class AIService:
    """通义千问AI服务类"""

    def __init__(self):
        """初始化AI服务"""
        dashscope.api_key = settings.dashscope_api_key

    def call_qwen(self, prompt: str, model: str = None) -> str:
        """
        调用通义千问生成文本

        Args:
            prompt: 提示词
            model: 模型名称，默认使用配置中的模型

        Returns:
            生成的文本内容
        """
        model = model or settings.qwen_model

        # 检查API密钥
        if not settings.dashscope_api_key or settings.dashscope_api_key == "":
            return "错误: 未配置通义千问API密钥。请在.env文件中设置DASHSCOPE_API_KEY。"

        try:
            response = Generation.call(
                model=model,
                prompt=prompt,
                result_format='message'
            )

            if response.status_code == 200:
                return response.output.choices[0]['message']['content']
            else:
                error_msg = response.message if hasattr(response, 'message') else str(response)
                return f"抱歉，AI服务调用失败: {error_msg}。请检查API密钥配置或稍后重试。"

        except Exception as e:
            return f"抱歉，AI服务调用异常: {str(e)}。请检查网络连接或联系管理员。"

    def get_embedding(self, text: str) -> List[float]:
        """
        获取文本的向量表示

        Args:
            text: 输入文本

        Returns:
            向量列表
        """
        try:
            from dashscope import TextEmbedding

            response = TextEmbedding.call(
                model=settings.qwen_embedding_model,
                input=text
            )

            if response.status_code == 200:
                return response.output['embeddings'][0]['embedding']
            else:
                raise Exception(f"Embedding API调用失败: {response.message}")

        except Exception as e:
            # 如果embedding API不可用，返回一个零向量
            print(f"警告: Embedding获取失败，使用零向量: {str(e)}")
            return [0.0] * 1536  # 默认维度

    def parse_fundamental(self, raw_input: str, stock_code: str) -> Dict:
        """
        使用AI解析基本面信息

        Args:
            raw_input: 用户原始输入
            stock_code: 股票代码

        Returns:
            结构化的基本面信息字典
        """
        prompt = f"""你是一个专业的股票研究助手。请将以下股票研究内容整理为结构化格式。

股票代码: {stock_code}

请提取以下信息（如果内容中没有提及，请填写"未提及"）：
1. 核心技术
2. 行业地位
3. 未来发展战略和计划
4. 子公司、并购公司及高管交叉任职情况
5. 收购并购计划
6. 估值（亿元）

原始研究内容：
{raw_input}

请以JSON格式返回，格式如下：
{{
    "stock_name": "股票名称",
    "core_technology": "核心技术描述",
    "industry_position": "行业地位描述",
    "future_strategy": "未来发展战略",
    "subsidiary_info": "子公司信息",
    "merger_plans": "收购并购计划",
    "valuation": "估值信息"
}}

只返回JSON，不要有其他内容。"""

        response = self.call_qwen(prompt)

        # 调试：打印原始响应
        print(f"=== AI解析调试: stock_code={stock_code}")
        print(f"=== AI原始响应 (前500字符): {response[:500] if response else 'None'}")

        # 尝试解析JSON
        try:
            # 清理可能的markdown标记
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            response = response.strip()

            result = json.loads(response)
            print(f"=== AI解析成功")
            return result
        except json.JSONDecodeError as e:
            # 解析失败，打印详细错误信息
            print(f"=== AI解析失败 JSONDecodeError: {e}")
            print(f"=== 清理后的响应 (前500字符): {response[:500]}")
            # 解析失败，返回默认结构
            return {
                "stock_name": "",
                "core_technology": "AI解析失败，请手动填写",
                "industry_position": "AI解析失败，请手动填写",
                "future_strategy": "AI解析失败，请手动填写",
                "subsidiary_info": "AI解析失败，请手动填写",
                "merger_plans": "AI解析失败，请手动填写",
                "valuation": "AI解析失败，请手动填写"
            }

    def parse_operation_logic(self, raw_input: str, stock_code: str) -> Dict:
        """
        使用AI解析操作逻辑

        Args:
            raw_input: 用户原始输入
            stock_code: 股票代码

        Returns:
            结构化的操作逻辑字典
        """
        prompt = f"""你是一个专业的股票操作策略助手。请分析以下股票操作逻辑。

股票代码: {stock_code}

请提取以下信息：
1. 操作逻辑：具体的买卖策略和时机
2. 方法论：背后的投资理念和逻辑

原始内容：
{raw_input}

请以JSON格式返回：
{{
    "operation_logic": "操作逻辑摘要",
    "methodology": "投资方法论总结"
}}

只返回JSON，不要有其他内容。"""

        response = self.call_qwen(prompt)

        try:
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            response = response.strip()

            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "operation_logic": raw_input[:200] + "...",
                "methodology": "AI解析失败"
            }

    def generate_concept_logic(self, concept_name: str, stock_name: str) -> str:
        """
        根据概念名称和股票生成炒作逻辑

        Args:
            concept_name: 概念名称
            stock_name: 股票名称

        Returns:
            炒作逻辑描述
        """
        prompt = f"""请简要分析"{stock_name}"在"{concept_name}"概念中的炒作逻辑和看点。

请从以下角度分析：
1. 该概念的市场热度
2. 该股票在概念中的受益逻辑
3. 炒作时点和催化剂

请用1-2句话概括，不要超过100字。"""

        return self.call_qwen(prompt)

    def chat_with_context(
        self,
        query: str,
        context_fundamentals: List[Dict],
        context_concepts: List[Dict],
        context_methodologies: List[Dict],
        history: List[Dict] = None
    ) -> str:
        """
        基于上下文进行对话

        Args:
            query: 用户问题
            context_fundamentals: 基本面上下文
            context_concepts: 概念上下文
            context_methodologies: 方法论上下文
            history: 对话历史

        Returns:
            AI回答
        """
        # 构建上下文
        context_parts = []

        if context_fundamentals:
            context_parts.append("【相关基本面信息】")
            for item in context_fundamentals[:3]:
                stock_name = item.get("metadata", {}).get("stock_name", "未知")
                content = item.get("document", "")[:300]
                context_parts.append(f"- {stock_name}: {content}...")

        if context_concepts:
            context_parts.append("\n【相关概念信息】")
            for item in context_concepts[:3]:
                concept_name = item.get("metadata", {}).get("concept_name", "未知")
                stock_code = item.get("metadata", {}).get("stock_code", "")
                content = item.get("document", "")[:200]
                context_parts.append(f"- {stock_code}({concept_name}): {content}...")

        if context_methodologies:
            context_parts.append("\n【相关方法论】")
            for item in context_methodologies[:3]:
                stock_code = item.get("metadata", {}).get("stock_code", "")
                content = item.get("document", "")[:200]
                context_parts.append(f"- {stock_code}: {content}...")

        context = "\n".join(context_parts)

        # 构建对话历史
        history_str = ""
        if history:
            for msg in history[-5:]:  # 只保留最近5轮对话
                role = "用户" if msg["role"] == "user" else "助手"
                history_str += f"{role}: {msg['content']}\n"

        # 构建提示词
        if context:
            # 有上下文信息
            prompt = f"""你是一个专业的股票投资助手，根据用户的研究笔记回答问题。

{context}

【对话历史】
{history_str}

【用户问题】
{query}

请根据以上信息回答用户的问题。如果信息不足，请告诉用户。回答要专业、简洁、有针对性。"""
        else:
            # 没有上下文信息
            prompt = f"""你是一个专业的股票投资助手。

【对话历史】
{history_str}

【用户问题】
{query}

注意: 当前数据库中没有相关的股票研究资料。请根据你的专业知识回答问题，同时建议用户先添加股票基本信息和操作逻辑，以便提供更有针对性的建议。

回答要专业、简洁、有针对性。"""

        return self.call_qwen(prompt)

    def summarize_methodology(self, all_operations: List[Dict]) -> str:
        """
        总结用户的方法论

        Args:
            all_operations: 所有操作逻辑记录

        Returns:
            方法论总结
        """
        if not all_operations:
            return "暂无操作记录，请添加股票操作逻辑后生成总结。"

        operations_text = ""
        for op in all_operations[:20]:  # 最多总结20条
            stock_code = op.get("stock_code", "未知")
            logic = op.get("operation_logic", op.get("raw_input", ""))[:300]
            operations_text += f"\n【{stock_code}】\n{logic}\n"

        prompt = f"""请总结以下股票操作记录中体现的投资方法论：

{operations_text}

请从以下角度总结：
1. 选股思路和偏好
2. 买卖时机把握
3. 风险控制策略
4. 整体投资理念

请用简洁的语言概括，帮助用户理解自己的投资风格。"""

        try:
            result = self.call_qwen(prompt)
            # 检查是否返回了错误信息
            if result.startswith("错误:") or result.startswith("抱歉"):
                return f"方法论总结生成失败: {result}"
            return result
        except Exception as e:
            return f"方法论总结生成失败: {str(e)}"


# 全局AI服务实例
_ai_service = None


def get_ai_service() -> AIService:
    """获取AI服务实例（单例）"""
    global _ai_service
    if _ai_service is None:
        _ai_service = AIService()
    return _ai_service
