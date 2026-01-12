"""
表格解析服务 - 概念表格专用

标准表格格式：
| 一级分类 | 二级分类 | 个股 | 业务相关 | 信源 |
|----------|----------|------|----------|------|
| AI芯片   | 算力芯片 | 寒武纪 | 公司主营AI训练芯片... | 研报 |

数据映射：
- 一级分类 → concept_name（概念名称）
- 二级分类 → category（细分分类）
- 个股 → stock_code（股票代码）
- 业务相关 → business_related
- 信源 → source
"""
import os
import re
import uuid
from typing import List, Dict
import pandas as pd
from pathlib import Path
from datetime import datetime

from backend.config import settings

# 安全配置
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {".xlsx", ".xls", ".jpg", ".jpeg", ".png", ".bmp"}


class TableParserService:
    """概念表格解析服务类"""

    def __init__(self):
        self.upload_dir = Path(settings.upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def _validate_file(self, file_content: bytes, filename: str) -> tuple[bool, str]:
        """验证上传文件的安全性"""
        if len(file_content) > MAX_FILE_SIZE:
            return False, f"文件大小超过限制 ({MAX_FILE_SIZE / 1024 / 1024}MB)"
        if not filename or len(filename) > 255:
            return False, "文件名无效"
        file_ext = Path(filename).suffix.lower()
        if file_ext not in ALLOWED_EXTENSIONS:
            return False, f"不支持的文件类型: {file_ext}"
        if ".." in filename or "/" in filename or "\\" in filename:
            return False, "文件名包含非法字符"
        return True, ""

    def _generate_safe_filename(self, original_filename: str) -> str:
        """生成安全的文件名"""
        file_ext = Path(original_filename).suffix.lower()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = uuid.uuid4().hex[:8]
        return f"{timestamp}_{unique_id}{file_ext}"

    def _extract_stock_code(self, stock_info: str) -> str:
        """从股票信息中提取股票代码"""
        # 提取6位数字作为股票代码
        match = re.search(r"\d{6}", str(stock_info))
        if match:
            return match.group()
        # 如果没有数字代码，返回原始信息（可能是股票名称）
        return str(stock_info).strip()

    def parse_excel_file(self, file_path: str) -> Dict:
        """解析Excel文件"""
        try:
            df = pd.read_excel(file_path)
            result = self._extract_concepts_from_df(df)
            return {
                "success": True,
                "message": f"成功解析 {len(result['concepts'])} 条概念关联",
                "file_name": Path(file_path).name,
                "concepts": result["concepts"]
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Excel解析失败: {str(e)}",
                "concepts": []
            }

    def _extract_concepts_from_df(self, df: pd.DataFrame) -> Dict:
        """
        从DataFrame中提取概念数据

        标准格式：一级分类 | 二级分类 | 个股 | 业务相关 | 信源
        """
        concepts = []

        # 标准化列名
        df.columns = df.columns.astype(str).str.strip()

        # 查找各列
        primary_col = None   # 一级分类
        secondary_col = None  # 二级分类
        stock_col = None      # 个股
        business_col = None   # 业务相关
        source_col = None     # 信源

        # 根据列名识别
        for col in df.columns:
            col_lower = col.lower()
            if "一级分类" in col or "主分类" in col or "大主题" in col:
                primary_col = col
            elif "二级分类" in col or "子分类" in col or "细分" in col:
                secondary_col = col
            elif "个股" in col or "股票" in col or "代码" in col or "名称" in col:
                stock_col = col
            elif "业务相关" in col or "业务" in col:
                business_col = col
            elif "信源" in col or "来源" in col:
                source_col = col

        # 如果找不到，按列索引顺序
        if not primary_col and len(df.columns) >= 1:
            primary_col = df.columns[0]
        if not secondary_col and len(df.columns) >= 2:
            secondary_col = df.columns[1]
        if not stock_col and len(df.columns) >= 3:
            stock_col = df.columns[2]
        if not business_col and len(df.columns) >= 4:
            business_col = df.columns[3]
        if not source_col and len(df.columns) >= 5:
            source_col = df.columns[4]

        # 打印调试信息
        print(f"[DEBUG] 识别到的列: primary={primary_col}, secondary={secondary_col}, stock={stock_col}, business={business_col}, source={source_col}")
        print(f"[DEBUG] DataFrame 行数: {len(df)}")
        print(f"[DEBUG] DataFrame 前5行:\n{df.head()}")

        # 表头关键字（用于跳过表头行）
        header_keywords = ["一级分类", "二级分类", "个股", "业务相关", "信源", "分类", "概念", "股票代码", "股票名称"]

        # 提取数据
        row_count = 0
        for idx, row in df.iterrows():
            primary = row.get(primary_col, "")
            stock_info = row.get(stock_col, "")
            secondary = row.get(secondary_col, "") if secondary_col else ""
            business = row.get(business_col, "") if business_col else ""
            source = row.get(source_col, "") if source_col else ""

            # 检查是否为表头行（任何列包含表头关键字）
            is_header = False
            for col in df.columns:
                val = str(row.get(col, "")).strip()
                if any(keyword in val for keyword in header_keywords):
                    is_header = True
                    break

            if is_header:
                print(f"[DEBUG] 跳过表头行 {idx}")
                continue

            # 检查关键列是否为空
            stock_str = str(stock_info).strip() if not pd.isna(stock_info) else ""
            primary_str = str(primary).strip() if not pd.isna(primary) else ""

            # 跳过完全空行
            if not stock_str and not primary_str:
                print(f"[DEBUG] 跳过空行 {idx}")
                continue

            # 个股和一级分类必须有值
            if not stock_str or stock_str in ["nan", "个股", "股票代码", "股票名称"]:
                print(f"[DEBUG] 跳过（无个股） {idx}: stock_info={stock_info}")
                continue

            if not primary_str or primary_str in ["nan", "一级分类"]:
                print(f"[DEBUG] 跳过（无一级分类） {idx}: primary={primary}")
                continue

            # 提取数据
            stock_code = self._extract_stock_code(stock_str)
            concept_name = primary_str
            category = secondary.strip() if secondary and not pd.isna(secondary) else None
            business_related = business.strip() if business and not pd.isna(business) else None
            source_info = source.strip() if source and not pd.isna(source) else "Excel表格"

            # 生成炒作逻辑
            hype_logic = self._generate_hype_logic(category, business_related)

            concepts.append({
                "stock_code": stock_code,
                "concept_name": concept_name,
                "category": category,
                "business_related": business_related,
                "hype_logic": hype_logic,
                "source": source_info
            })

            row_count += 1
            print(f"[DEBUG] 成功解析行 {idx}: {concept_name} - {stock_code}")

        print(f"[DEBUG] 总共解析 {row_count} 行数据")
        return {"concepts": concepts}

    def _generate_hype_logic(self, category: str, business_related: str) -> str:
        """生成炒作逻辑"""
        parts = []
        if category:
            parts.append(f"【分类】{category}")
        if business_related:
            parts.append(f"【业务】{business_related}")
        return " | ".join(parts) if parts else None

    def parse_image_file(self, file_path: str) -> Dict:
        """解析图片中的表格（OCR）"""
        return {
            "success": False,
            "message": "图片解析功能暂未启用，请使用Excel格式",
            "concepts": []
        }

    def parse_table_file(self, file_content: bytes, filename: str) -> Dict:
        """解析上传的表格文件"""
        # 验证文件
        is_valid, error_msg = self._validate_file(file_content, filename)
        if not is_valid:
            return {"success": False, "message": error_msg, "concepts": []}

        # 生成安全文件名
        safe_filename = self._generate_safe_filename(filename)
        file_path = self.upload_dir / safe_filename

        # 保存并解析
        try:
            with open(file_path, "wb") as f:
                f.write(file_content)

            ext = Path(filename).suffix.lower()
            if ext in [".xlsx", ".xls"]:
                result = self.parse_excel_file(str(file_path))
            else:
                result = {"success": False, "message": f"不支持的文件格式: {ext}", "concepts": []}

            return result
        except Exception as e:
            return {"success": False, "message": f"文件解析失败: {str(e)}", "concepts": []}
        finally:
            # 清理临时文件
            try:
                if file_path.exists():
                    file_path.unlink()
            except:
                pass


# 全局服务实例
_table_parser_service = None


def get_table_parser_service() -> TableParserService:
    """获取表格解析服务实例（单例）"""
    global _table_parser_service
    if _table_parser_service is None:
        _table_parser_service = TableParserService()
    return _table_parser_service
