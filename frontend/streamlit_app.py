"""
Streamlit前端界面
AI股票智能体系统
"""
import streamlit as st
import requests
from datetime import datetime
from streamlit_quill import st_quill
import re

# ==================== 配置 ====================
st.set_page_config(
    page_title="AI股票智能体",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API基础URL
API_BASE_URL = "http://localhost:8000"

# ==================== 自定义样式 ====================
st.markdown("""
<style>
/* 标签页样式优化 */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background-color: #f0f2f6;
    padding: 8px;
    border-radius: 12px;
    margin-bottom: 20px;
}

.stTabs [data-baseweb="tab"] {
    border-radius: 8px;
    padding: 12px 24px;
    font-size: 16px;
    font-weight: 600;
    transition: all 0.2s ease;
}

/* 未选中的标签 */
.stTabs [aria-selected="false"] {
    background-color: transparent;
    color: #667788;
}

.stTabs [aria-selected="false"]:hover {
    background-color: #e1e4e8;
    color: #1f2937;
}

/* 选中的标签 */
.stTabs [aria-selected="true"] {
    background-color: #ffffff;
    color: #0066cc;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

/* 隐藏默认的边框 */
.stTabs [data-baseweb="tab-list"] {
    border: none;
}
</style>
""", unsafe_allow_html=True)

# ==================== 初始化Session ====================
if "page" not in st.session_state:
    st.session_state.page = "📊 基本面管理"
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "current_stock" not in st.session_state:
    st.session_state.current_stock = ""
# 删除确认状态
if "delete_confirm" not in st.session_state:
    st.session_state.delete_confirm = {}
# 批量删除模式
if "batch_delete_mode" not in st.session_state:
    st.session_state.batch_delete_mode = False
# 删除成功消息
if "delete_success_msg" not in st.session_state:
    st.session_state.delete_success_msg = None
# 基本面编辑状态
if "editing_fundamental_stock" not in st.session_state:
    st.session_state.editing_fundamental_stock = None
# 操作逻辑编辑状态
if "editing_operation_stock" not in st.session_state:
    st.session_state.editing_operation_stock = None
# 概念编辑状态
if "editing_concept" not in st.session_state:
    st.session_state.editing_concept = None
# 侧边栏缓存（避免每次 rerun 都调用 API）
if "sidebar_cache" not in st.session_state:
    st.session_state.sidebar_cache = {}
if "sidebar_cache_time" not in st.session_state:
    st.session_state.sidebar_cache_time = 0


# ==================== 工具函数 ====================
@st.cache_data(ttl=600)  # 静态数据：10分钟缓存
def api_get_static(endpoint: str):
    """GET请求 - 静态数据（股票列表、概念列表等）"""
    try:
        response = requests.get(f"{API_BASE_URL}{endpoint}", timeout=30)
        return response.json() if response.status_code == 200 else None
    except Exception as e:
        st.error(f"请求失败: {str(e)}")
        return None


@st.cache_data(ttl=300)  # 统计数据：5分钟缓存
def api_get_stats(endpoint: str):
    """GET请求 - 统计数据"""
    try:
        response = requests.get(f"{API_BASE_URL}{endpoint}", timeout=30)
        return response.json() if response.status_code == 200 else None
    except Exception as e:
        st.error(f"请求失败: {str(e)}")
        return None


@st.cache_data(ttl=60)  # 动态数据：1分钟缓存
def api_get(endpoint: str):
    """GET请求 - 动态数据（默认）"""
    try:
        response = requests.get(f"{API_BASE_URL}{endpoint}", timeout=30)
        return response.json() if response.status_code == 200 else None
    except Exception as e:
        st.error(f"请求失败: {str(e)}")
        return None


# 清除缓存的辅助函数 - 支持选择性清除
def clear_api_cache(cache_type: str = "all", cache_key: str = None):
    """
    清除API缓存

    Args:
        cache_type: 缓存类型 "all" | "static" | "stats" | "dynamic" | "sidebar"
        cache_key: 特定的侧边栏缓存键
    """
    try:
        if cache_type in ("all", "static"):
            api_get_static.clear()
        if cache_type in ("all", "stats"):
            api_get_stats.clear()
        if cache_type in ("all", "dynamic"):
            api_get.clear()
        if cache_type in ("all", "sidebar"):
            if cache_key:
                if cache_key in st.session_state.sidebar_cache:
                    del st.session_state.sidebar_cache[cache_key]
            else:
                st.session_state.sidebar_cache = {}
                st.session_state.sidebar_cache_time = 0
        if cache_type == "all":
            st.cache_data.clear()
    except:
        pass


def html_to_text(html_content: str) -> str:
    """从 HTML 中提取纯文本用于预览"""
    if not html_content:
        return ""
    # 移除 HTML 标签
    text = re.sub(r'<[^>]+>', '', html_content)
    # 解码 HTML 实体
    text = text.replace('&nbsp;', ' ').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&')
    # 移除多余空格
    text = ' '.join(text.split())
    return text


def api_post(endpoint: str, data: dict = None, files: dict = None, method: str = "POST", clear_cache: bool = True):
    """POST/PUT/DELETE 请求"""
    try:
        if method == "DELETE":
            response = requests.delete(f"{API_BASE_URL}{endpoint}", timeout=30)
        elif method == "PUT":
            response = requests.put(
                f"{API_BASE_URL}{endpoint}",
                json=data,
                timeout=30
            )
        elif files:
            # 文件上传，增加超时时间
            response = requests.post(
                f"{API_BASE_URL}{endpoint}",
                files=files,
                timeout=120  # 120秒超时
            )
        else:
            response = requests.post(
                f"{API_BASE_URL}{endpoint}",
                json=data,
                timeout=30
            )
        if response.status_code == 200:
            # POST/PUT/DELETE 操作后清除缓存
            if clear_cache and method in ["POST", "PUT", "DELETE"]:
                clear_api_cache()
            return response.json()
        else:
            try:
                error_detail = response.json()
                st.error(f"服务器返回错误: {response.status_code}")
                st.error(f"详情: {error_detail.get('message', str(error_detail))}")
            except:
                st.error(f"服务器返回错误: {response.status_code} - {response.text[:200]}")
            return None
    except requests.exceptions.Timeout:
        st.error("请求超时，文件可能太大或网络较慢")
        return None
    except requests.exceptions.ConnectionError as e:
        st.error(f"连接失败: {str(e)}")
        st.error("请确认后端服务正在运行 (http://localhost:8000)")
        return None
    except Exception as e:
        st.error(f"请求失败: {type(e).__name__}: {str(e)}")
        return None


# ==================== 侧边栏 ====================
with st.sidebar:
    st.title("📈 AI股票智能体")
    st.markdown("---")

    # 模块导航
    st.markdown("### 功能模块")

    # 初始化当前页面
    if "current_page" not in st.session_state:
        st.session_state.current_page = "fundamental"

    # 导航按钮
    if st.button("📊 基本面管理", use_container_width=True, type="primary" if st.session_state.current_page == "fundamental" else "secondary"):
        st.session_state.current_page = "fundamental"
        st.rerun()

    if st.button("🏷️ 概念管理", use_container_width=True, type="primary" if st.session_state.current_page == "concept" else "secondary"):
        st.session_state.current_page = "concept"
        st.rerun()

    if st.button("📈 操作逻辑", use_container_width=True, type="primary" if st.session_state.current_page == "operation" else "secondary"):
        st.session_state.current_page = "operation"
        st.rerun()

    if st.button("🤖 智能体对话", use_container_width=True, type="primary" if st.session_state.current_page == "agent" else "secondary"):
        st.session_state.current_page = "agent"
        st.rerun()

    if st.button("🔧 提示词管理", use_container_width=True, type="primary" if st.session_state.current_page == "prompt" else "secondary"):
        st.session_state.current_page = "prompt"
        st.rerun()

    if st.button("📝 备忘录", use_container_width=True, type="primary" if st.session_state.current_page == "memo" else "secondary"):
        st.session_state.current_page = "memo"
        st.rerun()

    st.markdown("---")

    # 备忘录提醒
    st.markdown("### 📅 提醒事项")
    reminders_data = api_get("/api/memos/reminders/upcoming?days=7")
    if reminders_data and reminders_data.get("count", 0) > 0:
        for r in reminders_data.get("reminders", []):
            from datetime import datetime
            rd = datetime.fromisoformat(r["reminder_date"])
            time_str = rd.strftime("%m-%d %H:%M")

            # 显示提醒
            if r["is_today"]:
                st.warning(f"⏰ 今天\n{time_str}\n{r['title']}")
            elif r["days_until"] == 1:
                st.info(f"📅 明天\n{time_str}\n{r['title']}")
            else:
                st.caption(f"📆 {r['days_until']}天后\n{time_str}\n{r['title']}")
            st.markdown("---")
    else:
        st.caption("暂无即将到期的提醒")

    st.markdown("---")
    st.caption("Powered by 通义千问")


# ==================== 主内容区 ====================

# 基本面管理页面
if st.session_state.current_page == "fundamental":
    st.header("📊 基本面信息管理")

    # 添加基本面信息
    with st.expander("➕ 添加基本面信息", expanded=False):
        # 使用动态 key 来实现清空功能
        if "fund_clear_counter" not in st.session_state:
            st.session_state.fund_clear_counter = 0

        input_key = f"fund_input_{st.session_state.fund_clear_counter}"

        col1, col2 = st.columns(2)
        with col1:
            stock_code = st.text_input("股票代码", placeholder="例如: 600519", key=f"{input_key}_code")
        with col2:
            stock_name = st.text_input("股票名称", placeholder="例如: 贵州茅台", key=f"{input_key}_name")

        # 使用富文本编辑器
        st.markdown("###### 研究内容")
        try:
            raw_input = st_quill(
                value=st.session_state.get(f"fund_input_html_{st.session_state.fund_clear_counter}", ""),
                key=f"fund_quill_{st.session_state.fund_clear_counter}",
                html=True
            )
        except Exception as e:
            # 如果富文本编辑器失败，回退到普通文本框
            st.warning("富文本编辑器加载失败，使用普通文本框")
            raw_input = st.text_area(
                "研究内容",
                placeholder="请输入你的股票研究内容...",
                height=200,
                key=f"{input_key}_raw"
            )

        st.caption("💡 提示：富文本编辑器支持表格、字体颜色、对齐方式、图片等格式")

        # 按钮行
        col_submit, col_clear = st.columns([1, 1])
        with col_submit:
            if st.button("💾 保存", type="primary", key=f"{input_key}_submit"):
                if stock_code and raw_input:
                    with st.spinner("正在保存..."):
                        result = api_post("/api/fundamental/add", {
                            "stock_code": stock_code,
                            "stock_name": stock_name,
                            "raw_input": raw_input
                        })
                        if result:
                            st.success("✅ 保存成功！")
                            st.json(result)
                            st.rerun()
                else:
                    st.warning("请填写股票代码和研究内容")

        with col_clear:
            if st.button("🗑️ 清空", type="secondary", key=f"{input_key}_clear"):
                st.session_state.fund_clear_counter += 1
                st.rerun()

    st.markdown("---")

    # 查看基本面信息
    st.subheader("📋 已保存的基本面信息")

    # 编辑模式
    if st.session_state.editing_fundamental_stock:
        col_back, col_title = st.columns([1, 5])
        with col_back:
            if st.button("⬅️ 返回列表", key="back_to_fund_list"):
                st.session_state.editing_fundamental_stock = None
                st.rerun()
        with col_title:
            st.info(f"📝 正在编辑: {st.session_state.editing_fundamental_stock}")

        # 获取现有数据
        fundamental_data = api_get(f"/api/fundamental/{st.session_state.editing_fundamental_stock}")

        if fundamental_data:
            col1, col2 = st.columns(2)
            with col1:
                edit_code = st.text_input("股票代码", value=fundamental_data.get('stock_code', ''), key="edit_fund_code")
            with col2:
                edit_name = st.text_input("股票名称", value=fundamental_data.get('stock_name', ''), key="edit_fund_name")

            # 使用富文本编辑器
            st.markdown("###### 研究内容")
            try:
                edit_raw = st_quill(
                    value=fundamental_data.get('raw_input', ''),
                    key="edit_fund_quill",
                    html=True
                )
            except Exception as e:
                # 如果富文本编辑器失败，回退到普通文本框
                st.warning("富文本编辑器加载失败，使用普通文本框")
                edit_raw = st.text_area(
                    "研究内容",
                    value=fundamental_data.get('raw_input', ''),
                    height=200,
                    key="edit_fund_raw"
                )

            st.caption("💡 提示：富文本编辑器支持表格、字体颜色、对齐方式、图片等格式")

            # 操作按钮
            col_save, col_delete, col_cancel = st.columns([1, 1, 1])
            with col_save:
                if st.button("💾 保存修改", type="primary", key="save_fund_edit"):
                    update_data = {
                        "stock_code": edit_code,
                        "stock_name": edit_name,
                        "raw_input": edit_raw
                    }
                    result = api_post(f"/api/fundamental/{st.session_state.editing_fundamental_stock}", update_data, method="PUT")
                    if result:
                        st.success("✅ 修改成功！")
                        st.session_state.editing_fundamental_stock = None
                        st.rerun()

            with col_delete:
                if st.button("🗑️ 删除", type="secondary", key="delete_fund_edit"):
                    if st.session_state.get(f"confirm_delete_fund_{st.session_state.editing_fundamental_stock}", False):
                        result = api_post(f"/api/fundamental/{st.session_state.editing_fundamental_stock}", method="DELETE")
                        if result:
                            st.success("✅ 删除成功！")
                            st.session_state.editing_fundamental_stock = None
                            st.rerun()
                    else:
                        st.session_state[f"confirm_delete_fund_{st.session_state.editing_fundamental_stock}"] = True
                        st.warning("⚠️ 再次点击确认删除")

            with col_cancel:
                if st.button("❌ 取消", key="cancel_fund_edit"):
                    st.session_state.editing_fundamental_stock = None
                    # 清除删除确认状态
                    if f"confirm_delete_fund_{st.session_state.editing_fundamental_stock}" in st.session_state:
                        del st.session_state[f"confirm_delete_fund_{st.session_state.editing_fundamental_stock}"]
                    st.rerun()
        else:
            st.error("获取数据失败")
            if st.button("返回", key="back_from_edit"):
                st.session_state.editing_fundamental_stock = None
                st.rerun()

    else:
        # 列表和搜索模式 - 上下布局
        st.markdown("##### 🔍 搜索")
        search_code = st.text_input("搜索股票代码或名称", placeholder="输入股票代码或名称查询", key="fund_search")
        if search_code:
            import urllib.parse
            encoded_keyword = urllib.parse.quote(search_code)
            fundamental = api_get(f"/api/fundamental/search?keyword={encoded_keyword}")
            if fundamental:
                stock_code_val = fundamental.get('stock_code', '')
                stock_name_val = fundamental.get('stock_name', '')
                if st.button(f"📝 {stock_name_val} ({stock_code_val})", key=f"search_result_{stock_code_val}"):
                    st.session_state.editing_fundamental_stock = stock_code_val
                    st.rerun()
            else:
                st.info("未找到该股票的基本面信息")

        st.markdown("---")

        st.markdown("##### 📋 股票列表")
        # 获取所有基本面信息（使用缓存）
        all_fundamentals = api_get_static("/api/fundamental")
        if all_fundamentals and len(all_fundamentals) > 0:
            # 去重：按股票代码只保留最新的
            seen_codes = {}
            for fund in all_fundamentals:
                code = fund.get('stock_code', '')
                name = fund.get('stock_name', code)
                if code and code not in seen_codes:
                    seen_codes[code] = name

            # 显示为简单链接列表
            for code, name in seen_codes.items():
                if st.button(f"{name} ({code})", key=f"fund_list_{code}"):
                    st.session_state.editing_fundamental_stock = code
                    st.rerun()
        else:
            st.info("暂无保存的基本面信息")


# ==================== 概念管理页 ====================
elif st.session_state.current_page == "concept":
    st.header("🏷️ 概念管理")

    # 查询概念详情
    with st.expander("🔍 查询概念详情", expanded=False):
        search_code = st.text_input("股票代码", placeholder="输入股票代码查询概念详情", key="concept_search")

        if search_code:
            concepts = api_get(f"/api/concept/{search_code}")
            if concepts and concepts.get("concepts"):
                st.write(f"### 找到 {len(concepts['concepts'])} 条概念关联")
                for c in concepts["concepts"]:
                    with st.expander(f"📌 {c['concept_name']}", expanded=False):
                        col1, col2 = st.columns(2)
                        with col1:
                            if c.get("category"):
                                st.markdown("**分类**")
                                st.info(c["category"])
                        with col2:
                            if c.get("source"):
                                st.caption(f"📎 来源: {c['source']}")
                        if c.get("business_related"):
                            st.markdown("**业务相关**")
                            st.info(c["business_related"])
                        if c.get("hype_logic"):
                            st.markdown("**炒作逻辑**")
                            st.success(c["hype_logic"])
            else:
                st.info("未找到该股票的概念信息")

    st.markdown("---")

    # 上传表格
    with st.expander("📤 上传概念表格", expanded=False):
        st.markdown("""
        支持上传以下格式：
        - **Excel文件**: .xlsx, .xls

        **标准表格格式**：
        | 一级分类 | 二级分类 | 个股 | 业务相关 | 信源 |
        |----------|----------|------|----------|------|
        | AI芯片   | 算力芯片 | 寒武纪 | 公司主营AI训练芯片... | 研报 |
        | AI芯片   | 存算一体 | 北京君正 | 存算一体芯片研发 | 新闻 |
        | 低空经济 | eVTOL整机 | 万丰奥威 | 飞机制造及零部件 | 研报 |

        **说明**：
        - **一级分类**：主要概念（如：AI芯片、低空经济）
        - **二级分类**：细分领域（如：算力芯片、eVTOL整机）
        - **个股**：公司名称或股票代码
        - **业务相关**：该公司在此概念下的具体业务描述
        - **信源**：信息来源（如：研报、年报、新闻）

        **注意**：同一概念中同一股票只会保留一条记录（自动去重）
        """)

        uploaded_file = st.file_uploader(
            "选择文件",
            type=["xlsx", "xls", "jpg", "jpeg", "png"],
            label_visibility="collapsed"
        )

        if uploaded_file and st.button("🚀 上传解析", type="primary"):
            with st.spinner("正在解析表格..."):
                files = {"file": (uploaded_file.name, uploaded_file, uploaded_file.type)}
                result = api_post("/api/concept/upload", files=files)
                if result and result.get("success"):
                    st.success(f"✅ {result.get('message', '解析成功')}")
                    st.write(f"- 解析: **{result.get('parsed_count', 0)}** 条")
                    st.write(f"- 保存: **{result.get('saved_count', 0)}** 条")
                    if result.get("duplicate_count", 0) > 0:
                        st.warning(f"- 跳过重复: **{result.get('duplicate_count', 0)}** 条")
                    if result.get("errors"):
                        st.error(f"- 错误: **{result.get('error_count', 0)}** 条")
                    st.rerun()
                elif result:
                    st.error(f"解析失败: {result.get('message', '未知错误')}")
                else:
                    st.error("解析失败: 无法连接到后端服务，请确保API服务正在运行")

    st.markdown("---")

    # 手动添加概念
    with st.expander("➕ 手动添加概念", expanded=False):
        col1, col2 = st.columns(2)
        with col1:
            stock_code = st.text_input("股票代码", key="concept_stock_code", placeholder="例如: 600519")
        with col2:
            concept_name = st.text_input("一级分类(概念名称)", key="concept_name", placeholder="例如: AI芯片")

        col3, col4 = st.columns(2)
        with col3:
            category = st.text_input("二级分类(细分)", key="concept_category", placeholder="例如: 算力芯片")
        with col4:
            source = st.text_input("来源", key="concept_source", placeholder="例如: 研报")

        business_related = st.text_area("业务相关", key="concept_business", placeholder="描述该公司在此概念下的具体业务...", height=80)

        col5, col6 = st.columns(2)
        with col5:
            if st.button("➕ 添加概念", type="secondary"):
                if stock_code and concept_name:
                    result = api_post("/api/concept/add", {
                        "stock_code": stock_code,
                        "concept_name": concept_name,
                        "category": category or None,
                        "business_related": business_related or None,
                        "source": source or None
                    })
                    if result and result.get("success"):
                        st.success("✅ 添加成功！")
                        st.rerun()
                    elif result and result.get("is_duplicate"):
                        st.warning(f"⚠️ {result.get('message', '已存在')}")
                    else:
                        st.error("添加失败，请重试")
                else:
                    st.warning("请填写股票代码和概念名称")

    st.markdown("---")

    # 查看所有概念
    st.subheader("🏷️ 概念列表")

    # 显示删除成功消息
    if st.session_state.delete_success_msg:
        st.success(st.session_state.delete_success_msg)
        st.session_state.delete_success_msg = None

    # 编辑模式 - 显示概念详情
    if st.session_state.editing_concept:
        col_back, col_title = st.columns([1, 5])
        with col_back:
            if st.button("⬅️ 返回列表", key="back_to_concept_list"):
                st.session_state.editing_concept = None
                st.rerun()
        with col_title:
            st.info(f"📝 正在查看: {st.session_state.editing_concept}")

        # 获取该概念的详细信息
        concept_stocks = api_get(f"/api/concept/stocks/{st.session_state.editing_concept}")

        if concept_stocks and concept_stocks.get("stocks"):
            stocks_list = concept_stocks["stocks"]

            # 按二级分类分组显示
            from collections import defaultdict
            category_groups = defaultdict(list)
            for stock in stocks_list:
                category = stock.get("category", "未分类")
                category_groups[category].append(stock)

            # 显示二级分类
            if len(category_groups) > 1 or "未分类" not in category_groups:
                st.markdown("### 📂 二级分类")
                for category, stocks in category_groups.items():
                    if category != "未分类":
                        with st.expander(f"🏷️ {category} ({len(stocks)}只股票)", expanded=False):
                            for stock in stocks:
                                st.write(f"• {stock.get('stock_name', stock.get('stock_code', ''))}")

            # 显示所有股票详情
            st.markdown("---")
            st.markdown(f"### 📈 相关股票 ({len(stocks_list)}只)")

            # 批量操作区域
            with st.container():
                col_batch1, col_batch2, col_batch3 = st.columns([2, 1, 1])
                with col_batch1:
                    st.markdown("**批量操作**")
                with col_batch2:
                    if st.button("🗑️ 批量删除选中", key="batch_delete", type="secondary"):
                        selected_to_delete = [
                            s["concept_id"] for s in stocks_list
                            if st.session_state.get(f"select_{s['concept_id']}", False)
                        ]
                        if selected_to_delete:
                            st.session_state["batch_delete_mode"] = True
                            st.rerun()
                        else:
                            st.warning("请先勾选要删除的项")
                with col_batch3:
                    if st.button("全选/取消全选", key="select_all"):
                        current_state = st.session_state.get("all_selected", False)
                        st.session_state["all_selected"] = not current_state
                        for s in stocks_list:
                            st.session_state[f"select_{s['concept_id']}"] = not current_state
                        st.rerun()

            # 批量删除确认
            if st.session_state.get("batch_delete_mode", False):
                selected_to_delete = [
                    s for s in stocks_list
                    if st.session_state.get(f"select_{s['concept_id']}", False)
                ]
                st.warning(f"即将删除 {len(selected_to_delete)} 条概念关联")
                col_confirm1, col_confirm2 = st.columns(2)
                with col_confirm1:
                    if st.button("✅ 确认批量删除", key="confirm_batch_delete", type="primary"):
                        success_count = 0
                        for s in selected_to_delete:
                            result = api_post(f"/api/concept/delete/{s['concept_id']}", method="DELETE")
                            if result and result.get("success"):
                                success_count += 1
                        st.session_state.delete_success_msg = f"✅ 成功删除 {success_count}/{len(selected_to_delete)} 条"
                        st.session_state["batch_delete_mode"] = False
                        for s in stocks_list:
                            st.session_state.pop(f"select_{s['concept_id']}", None)
                        st.rerun()
                with col_confirm2:
                    if st.button("❌ 取消", key="cancel_batch_delete"):
                        st.session_state["batch_delete_mode"] = False
                        st.rerun()

            # 股票列表
            for stock_info in stocks_list:
                stock_code = stock_info["stock_code"]
                concept_id = stock_info["concept_id"]

                with st.expander(f"📈 {stock_info.get('stock_name', stock_code)} ({stock_code})", expanded=False):
                    # 复选框（用于批量删除）
                    col_check, col_content = st.columns([1, 11])
                    with col_check:
                        st.checkbox(
                            "选择",
                            value=st.session_state.get(f"select_{concept_id}", False),
                            key=f"select_{concept_id}",
                            label_visibility="collapsed"
                        )

                    with col_content:
                        col1, col2, col3 = st.columns([3, 1, 1])

                        # 显示详情
                        with col1:
                            if stock_info.get("category"):
                                st.markdown("**📂 二级分类**")
                                st.info(stock_info["category"])
                            if stock_info.get("business_related"):
                                st.markdown("**💼 业务相关**")
                                st.info(stock_info["business_related"])
                            if stock_info.get("hype_logic"):
                                st.markdown("**📈 炒作逻辑**")
                                st.success(stock_info["hype_logic"])

                        # 来源和时间
                        with col2:
                            if stock_info.get("created_at"):
                                created_time = stock_info['created_at'][:16] if len(stock_info['created_at']) > 16 else stock_info['created_at']
                                st.caption(f"🕒 {created_time}")
                            if stock_info.get("source"):
                                st.caption(f"📎 {stock_info['source']}")

                        with col3:
                            # 编辑按钮
                            if st.button(f"✏️ 编辑", key=f"edit_{concept_id}"):
                                st.session_state[f"edit_mode_{concept_id}"] = True
                                st.rerun()

                            # 删除按钮（两步确认）
                            delete_key = f"delete_{concept_id}"
                            if not st.session_state.delete_confirm.get(delete_key, False):
                                if st.button(f"🗑️ 删除", key=f"del_btn_{concept_id}"):
                                    st.session_state.delete_confirm[delete_key] = True
                                    st.rerun()
                            else:
                                col_del1, col_del2 = st.columns(2)
                                with col_del1:
                                    if st.button("✅ 确认", key=f"confirm_del_{concept_id}", type="primary"):
                                        result = api_post(f"/api/concept/delete/{concept_id}", method="DELETE")
                                        if result and result.get("success"):
                                            st.session_state.delete_success_msg = "✅ 已删除"
                                            st.session_state.delete_confirm.pop(delete_key, None)
                                            st.rerun()
                                        else:
                                            st.error(f"删除失败: {result.get('message', '未知错误') if result else '请求失败'}")
                                with col_del2:
                                    if st.button("❌ 取消", key=f"cancel_del_{concept_id}"):
                                        st.session_state.delete_confirm.pop(delete_key, None)
                                        st.rerun()

                        # 编辑模式
                        if st.session_state.get(f"edit_mode_{concept_id}", False):
                            st.markdown("---")
                            st.markdown("**✏️ 编辑概念**")

                            edit_category = st.text_input(
                                "二级分类",
                                value=stock_info.get("category", ""),
                                key=f"edit_category_{concept_id}"
                            )
                            edit_business = st.text_area(
                                "业务相关",
                                value=stock_info.get("business_related", ""),
                                key=f"edit_business_{concept_id}"
                            )
                            edit_source = st.text_input(
                                "来源",
                                value=stock_info.get("source", ""),
                                key=f"edit_source_{concept_id}"
                            )

                            col_edit1, col_edit2 = st.columns(2)
                            with col_edit1:
                                if st.button("💾 保存", key=f"save_{concept_id}", type="primary"):
                                    update_data = {
                                        "category": edit_category,
                                        "business_related": edit_business,
                                        "source": edit_source
                                    }

                                    result = api_post(
                                        f"/api/concept/update/{concept_id}",
                                        data=update_data,
                                        method="PUT"
                                    )
                                    if result and result.get("success"):
                                        st.success("✅ 更新成功")
                                        st.session_state[f"edit_mode_{concept_id}"] = False
                                        st.rerun()
                                    else:
                                        st.error(f"更新失败: {result.get('message', '未知错误') if result else '请求失败'}")

                            with col_edit2:
                                if st.button("❌ 取消", key=f"cancel_{concept_id}"):
                                    st.session_state[f"edit_mode_{concept_id}"] = False
                                    st.rerun()
        else:
            st.info("该概念暂无股票数据")

    else:
        # 列表模式 - 显示所有概念
        all_concepts = api_get("/api/concept")

        if all_concepts and all_concepts.get("concepts"):
            # 显示为简单链接列表（只显示概念名称）
            for concept in all_concepts["concepts"]:
                concept_name = concept.get("concept_name", "")
                stock_count = concept.get("stock_count", 0)
                if st.button(f"{concept_name} ({stock_count}只股票)", key=f"concept_list_{concept_name}"):
                    st.session_state.editing_concept = concept_name
                    st.rerun()
        else:
            st.info("暂无概念数据，请先添加概念")


# ==================== 操作逻辑页 ====================
elif st.session_state.current_page == "operation":
    st.header("📈 操作逻辑管理")

    # 添加操作逻辑
    with st.expander("➕ 添加操作逻辑", expanded=False):
        # 使用动态 key 来实现清空功能
        if "oper_clear_counter" not in st.session_state:
            st.session_state.oper_clear_counter = 0

        input_key = f"oper_input_{st.session_state.oper_clear_counter}"

        col1, col2 = st.columns(2)
        with col1:
            stock_code = st.text_input("股票代码", placeholder="例如: 600519", key=f"{input_key}_code")
        with col2:
            stock_name = st.text_input("股票名称", placeholder="例如: 贵州茅台", key=f"{input_key}_name")

        raw_input = st.text_area(
            "操作逻辑描述",
            placeholder="描述你的操作策略、买卖时机、风险控制等...",
            height=200,
            key=f"{input_key}_raw"
        )

        # 按钮行
        col_submit, col_clear = st.columns([1, 1])
        with col_submit:
            if st.button("💾 保存", type="primary", key=f"{input_key}_submit"):
                if stock_code and raw_input:
                    with st.spinner("正在保存..."):
                        result = api_post("/api/operation/add", {
                            "stock_code": stock_code,
                            "stock_name": stock_name,
                            "raw_input": raw_input
                        })
                        if result:
                            st.success("✅ 保存成功！")
                            st.json(result)
                            st.rerun()
                else:
                    st.warning("请填写股票代码和操作逻辑")

        with col_clear:
            if st.button("🗑️ 清空", type="secondary", key=f"{input_key}_clear"):
                st.session_state.oper_clear_counter += 1
                st.rerun()

    st.markdown("---")

    # 查看操作逻辑
    st.subheader("📋 操作逻辑记录")

    # 编辑模式
    if st.session_state.editing_operation_stock:
        col_back, col_title = st.columns([1, 5])
        with col_back:
            if st.button("⬅️ 返回列表", key="back_to_oper_list"):
                st.session_state.editing_operation_stock = None
                st.rerun()
        with col_title:
            st.info(f"📝 正在查看: {st.session_state.editing_operation_stock} 的操作逻辑")

        operations = api_get(f"/api/operation/{st.session_state.editing_operation_stock}")
        if operations and operations.get("operations"):
            for op in operations["operations"]:
                # 使用 columns 布局：标题 + 操作按钮
                col_title, col_delete = st.columns([5, 1])

                with col_title:
                    with st.expander(f"📅 {op['created_at'][:10]} {op['created_at'][11:19]}", expanded=False):
                        # 显示原始输入内容
                        if op.get("raw_input"):
                            st.markdown("**原始记录**")
                            st.info(op["raw_input"])

                        # 如果有解析后的内容也显示
                        if op.get("operation_logic"):
                            st.markdown("**操作逻辑**")
                            st.write(op["operation_logic"])
                        if op.get("methodology"):
                            st.markdown("**方法论**")
                            st.write(op["methodology"])

                with col_delete:
                    if st.button("🗑️", key=f"del_{op['id']}_edit", help="删除"):
                        if st.session_state.get(f"confirm_delete_oper_{op['id']}", False):
                            # 确认删除
                            result = api_post(f"/api/operation/{op['id']}", method="DELETE")
                            if result:
                                st.success("删除成功")
                                # 检查是否还有其他记录，如果没有则退出编辑模式
                                remaining = api_get(f"/api/operation/{st.session_state.editing_operation_stock}")
                                if not remaining or not remaining.get("operations"):
                                    st.session_state.editing_operation_stock = None
                                st.rerun()
                        else:
                            st.session_state[f"confirm_delete_oper_{op['id']}"] = True
                            st.rerun()

                # 删除确认
                if st.session_state.get(f"confirm_delete_oper_{op['id']}", False):
                    st.warning("⚠️ 确认要删除这条记录吗？请再次点击🗑️按钮确认。")

                # 编辑模式
                if st.session_state.get(f"edit_mode_oper_{op['id']}", False):
                    with st.expander("✏️ 编辑操作逻辑", expanded=False):
                        # 股票代码和名称输入框
                        col_code, col_name = st.columns(2)
                        with col_code:
                            edited_stock_code = st.text_input(
                                "股票代码",
                                value=op.get("stock_code", ""),
                                key=f"edit_code_oper_{op['id']}",
                                placeholder="例如: 600519"
                            )
                        with col_name:
                            edited_stock_name = st.text_input(
                                "股票名称",
                                value=op.get("stock_name", ""),
                                key=f"edit_name_oper_{op['id']}",
                                placeholder="例如: 贵州茅台"
                            )

                        edited_content = st.text_area(
                            "编辑内容",
                            value=op.get("raw_input", ""),
                            height=150,
                            key=f"edit_content_oper_{op['id']}"
                        )
                        col_save, col_cancel = st.columns(2)
                        with col_save:
                            if st.button("保存", key=f"save_oper_{op['id']}", type="primary"):
                                result = api_post(
                                    f"/api/operation/{op['id']}",
                                    data={
                                        "stock_code": edited_stock_code,
                                        "stock_name": edited_stock_name,
                                        "raw_input": edited_content
                                    },
                                    method="PUT"
                                )
                                if result:
                                    st.success("修改成功")
                                    st.session_state[f"edit_mode_oper_{op['id']}"] = False
                                    st.rerun()
                        with col_cancel:
                            if st.button("取消", key=f"cancel_oper_{op['id']}"):
                                st.session_state[f"edit_mode_oper_{op['id']}"] = False
                                st.session_state[f"confirm_delete_oper_{op['id']}"] = False
                                st.rerun()

                with col_title:
                    if st.button("✏️ 编辑", key=f"edit_{op['id']}_edit", help="编辑"):
                        st.session_state[f"edit_mode_oper_{op['id']}"] = True
                        st.rerun()

                st.markdown("---")
        else:
            st.info("该股票暂无操作逻辑记录")
            if st.button("返回", key="back_from_oper_edit"):
                st.session_state.editing_operation_stock = None
                st.rerun()

    else:
        # 搜索和股票列表 - 上下布局
        search_code = st.text_input("搜索股票代码", key="operation_search", placeholder="输入股票代码查询")
        if search_code:
            operations = api_get(f"/api/operation/{search_code}")
            if operations and operations.get("operations"):
                for op in operations["operations"]:
                    # 使用 columns 布局：标题 + 操作按钮
                    col_title, col_edit, col_delete = st.columns([4, 1, 1])

                    with col_title:
                        with st.expander(f"📅 {op['created_at'][:10]} {op['created_at'][11:19]}", expanded=False):
                            # 显示原始输入内容
                            if op.get("raw_input"):
                                st.markdown("**原始记录**")
                                st.info(op["raw_input"])

                            # 如果有解析后的内容也显示
                            if op.get("operation_logic"):
                                st.markdown("**操作逻辑**")
                                st.write(op["operation_logic"])
                            if op.get("methodology"):
                                st.markdown("**方法论**")
                                st.write(op["methodology"])

                    with col_edit:
                        if st.button("✏️", key=f"edit_{op['id']}", help="编辑"):
                            st.session_state[f"edit_mode_{op['id']}"] = True
                            st.rerun()

                    with col_delete:
                        if st.button("🗑️", key=f"del_{op['id']}", help="删除"):
                            if st.session_state.get(f"confirm_delete_{op['id']}", False):
                                # 确认删除
                                result = api_post(f"/api/operation/{op['id']}", method="DELETE")
                                if result:
                                    st.success("删除成功")
                                    st.rerun()
                            else:
                                st.session_state[f"confirm_delete_{op['id']}"] = True
                                st.rerun()

                    # 删除确认
                    if st.session_state.get(f"confirm_delete_{op['id']}", False):
                        st.warning("⚠️ 确认要删除这条记录吗？请再次点击🗑️按钮确认。")

                    # 编辑模式
                    if st.session_state.get(f"edit_mode_{op['id']}", False):
                        with st.expander("✏️ 编辑操作逻辑", expanded=False):
                            # 股票代码和名称输入框
                            col_code, col_name = st.columns(2)
                            with col_code:
                                edited_stock_code = st.text_input(
                                    "股票代码",
                                    value=op.get("stock_code", ""),
                                    key=f"edit_code_{op['id']}",
                                    placeholder="例如: 600519"
                                )
                            with col_name:
                                edited_stock_name = st.text_input(
                                    "股票名称",
                                    value=op.get("stock_name", ""),
                                    key=f"edit_name_{op['id']}",
                                    placeholder="例如: 贵州茅台"
                                )

                            edited_content = st.text_area(
                                "编辑内容",
                                value=op.get("raw_input", ""),
                                height=150,
                                key=f"edit_content_{op['id']}"
                            )
                            col_save, col_cancel = st.columns(2)
                            with col_save:
                                if st.button("保存", key=f"save_{op['id']}", type="primary"):
                                    result = api_post(
                                        f"/api/operation/{op['id']}",
                                        data={
                                            "stock_code": edited_stock_code,
                                            "stock_name": edited_stock_name,
                                            "raw_input": edited_content
                                        },
                                        method="PUT"
                                    )
                                    if result:
                                        st.success("修改成功")
                                        st.session_state[f"edit_mode_{op['id']}"] = False
                                        st.rerun()
                            with col_cancel:
                                if st.button("取消", key=f"cancel_{op['id']}"):
                                    st.session_state[f"edit_mode_{op['id']}"] = False
                                    st.session_state[f"confirm_delete_{op['id']}"] = False
                                    st.rerun()

                    st.markdown("---")
            else:
                st.info("未找到操作逻辑记录")

        st.markdown("---")
        st.markdown("##### 📋 股票列表")
        # 获取所有有操作逻辑的股票列表
        stocks_data = api_get("/api/operations/stocks")
        if stocks_data and stocks_data.get("stocks") and len(stocks_data["stocks"]) > 0:
            # 显示为简单链接列表（只显示股票名称）
            for stock in stocks_data["stocks"]:
                name = stock.get('stock_name', '')
                # 只显示股票名称
                if st.button(name, key=f"oper_list_{stock.get('stock_code', '')}"):
                    st.session_state.editing_operation_stock = stock.get('stock_code', '')
                    st.rerun()
        else:
            st.info("暂无操作逻辑记录")


# ==================== 智能体对话页 ====================
elif st.session_state.current_page == "agent":
    # 按照千问官网设计风格 - 紧凑布局
    st.markdown("""
    <style>
    /* 减少页面边距 */
    .main .block-container {
        padding-top: 1rem !important;
        padding-bottom: 1rem !important;
    }
    /* 减少标签页内容区边距 */
    [data-testid="stVerticalBlock"] {
        gap: 0.5rem !important;
    }
    /* 中央对话区域 */
    .chat-center {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: flex-start;
        padding: 1rem 0;
    }
    /* 欢迎标题 */
    .welcome-title {
        font-size: 1.5rem;
        font-weight: 500;
        color: #1f2937;
        margin-bottom: 1rem;
        text-align: center;
    }
    /* 对话历史容器 */
    .chat-history-container {
        max-width: 800px;
        margin: 0 auto;
    }
    /* 减少聊天消息间距 */
    .stChatMessage {
        padding: 0.5rem 1rem !important;
    }
    </style>
    """, unsafe_allow_html=True)

    # 顶部工具栏 - 紧凑风格
    col_left, col_center, col_right = st.columns([1, 3, 1])
    with col_left:
        if st.button("📄 新对话", key="new_chat_btn"):
            st.session_state.chat_history = []
            st.rerun()
    with col_center:
        st.markdown("<div style='text-align:center;'>**AI股票智能助手**</div>", unsafe_allow_html=True)
    with col_right:
        stats = api_get("/stats")
        if stats:
            st.caption(f"📊 {stats.get('total_stocks', 0)}")

    # ============= 对话区域 =============
    if not st.session_state.chat_history:
        # 无对话历史时，显示千问风格的中央输入界面
        st.markdown('<div class="chat-center">', unsafe_allow_html=True)
        st.markdown('<div class="welcome-title">👋 你好，我是AI股票投资助手</div>', unsafe_allow_html=True)

        # 大输入框
        with st.form(key="chat_form_center", clear_on_submit=True):
            user_input = st.text_area(
                "",
                placeholder="向我提问，比如：分析一下爱科赛博的基本面...",
                height=80,
                label_visibility="collapsed",
                key="center_input"
            )
            col_send, col_actions = st.columns([1, 2])
            with col_send:
                submit = st.form_submit_button("发送 🚀", use_container_width=True, type="primary")
            with col_actions:
                pass  # 占位，保持布局

        st.markdown('</div>', unsafe_allow_html=True)

        # 快捷功能按钮 - 紧凑
        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1:
            if st.button("📊 方法论", use_container_width=True, key="f_method"):
                st.session_state.chat_history.append({"role": "user", "content": "总结一下我的投资方法论"})
                st.rerun()
        with col_f2:
            if st.button("🎯 操作建议", use_container_width=True, key="f_advice"):
                st.session_state.chat_history.append({"role": "user", "content": "根据我的方法论，有什么操作建议？"})
                st.rerun()
        with col_f3:
            if st.button("📈 概念分析", use_container_width=True, key="f_concept"):
                st.session_state.chat_history.append({"role": "user", "content": "当前有哪些热门概念值得关注？"})
                st.rerun()

        # 底部功能提示 - 紧凑
        st.markdown("""
        <div style='display:flex;gap:30px;justify-content:center;margin-top:1rem;'>
            <div style='text-align:center;'><div style='font-size:16px;'>💼</div><div style='font-size:11px;color:#6b7280;'>基本面</div></div>
            <div style='text-align:center;'><div style='font-size:16px;'>🏷️</div><div style='font-size:11px;color:#6b7280;'>概念</div></div>
            <div style='text-align:center;'><div style='font-size:16px;'>📈</div><div style='font-size:11px;color:#6b7280;'>操作</div></div>
            <div style='text-align:center;'><div style='font-size:16px;'>🤖</div><div style='font-size:11px;color:#6b7280;'>智能分析</div></div>
        </div>
        """, unsafe_allow_html=True)
    else:
        # 有对话历史时，显示对话内容
        st.markdown('<div class="chat-history-container">', unsafe_allow_html=True)

        # 显示历史消息
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"], avatar="👤" if msg["role"] == "user" else "🤖"):
                st.markdown(msg["content"])

        st.markdown('</div>', unsafe_allow_html=True)

        # 底部输入框 - 紧凑
        with st.form(key="chat_form_bottom", clear_on_submit=True):
            col_input, col_btn = st.columns([5, 1])
            with col_input:
                user_input = st.text_input(
                    "💬",
                    placeholder="继续提问...",
                    label_visibility="collapsed"
                )
            with col_btn:
                submit = st.form_submit_button("发送", use_container_width=True)

    # 处理用户输入
    if submit and user_input:
        # 添加到历史
        st.session_state.chat_history.append({"role": "user", "content": user_input})

        # 获取AI回复
        with st.spinner("🤔 AI正在思考..."):
            try:
                response = api_post("/api/agent/chat", {
                    "query": user_input,
                    "history": st.session_state.chat_history
                })

                if response and isinstance(response, dict):
                    assistant_message = response.get("answer", "")
                    if not assistant_message:
                        assistant_message = "抱歉，AI没有返回任何回答。"

                    st.session_state.chat_history.append({"role": "assistant", "content": assistant_message})
                else:
                    error_msg = "⚠️ 服务返回异常，请重试。"
                    st.session_state.chat_history.append({"role": "assistant", "content": error_msg})

            except Exception as e:
                error_msg = f"❌ 对话出错: {str(e)}"
                st.session_state.chat_history.append({"role": "assistant", "content": error_msg})

        st.rerun()


# ==================== 提示词管理 ====================
elif st.session_state.current_page == "prompt":
    st.header("🔧 智能体提示词管理")

    # 左右分栏：左侧列表，右侧编辑
    col_list, col_edit = st.columns([1, 2])

    with col_list:
        st.subheader("📋 提示词列表")

        # 获取所有提示词
        prompts_data = api_get("/api/agent/prompts")

        if prompts_data and prompts_data.get("prompts"):
            prompts = prompts_data["prompts"]

            for prompt in prompts:
                with st.expander(f"**{prompt['prompt_name']}** ({prompt['prompt_type']})", expanded=False):
                    st.caption(prompt.get('description', '无描述'))

                    # 状态标记
                    if prompt.get('is_active') == 1:
                        st.success("✅ 已启用")
                    else:
                        st.warning("⏸️ 已禁用")

                    st.caption(f"更新时间: {prompt.get('updated_at', 'N/A')}")

                    # 操作按钮
                    col_btn1, col_btn2 = st.columns(2)
                    with col_btn1:
                        if st.button("✏️ 编辑", key=f"edit_{prompt['id']}", use_container_width=True):
                            st.session_state.edit_prompt_id = prompt['id']
                            st.rerun()
                    with col_btn2:
                        if st.button("🗑️ 删除", key=f"del_{prompt['id']}", use_container_width=True):
                            if st.session_state.get(f"confirm_del_{prompt['id']}", False):
                                # 执行删除
                                response = requests.delete(f"{API_BASE_URL}/api/agent/prompts/{prompt['id']}")
                                if response.status_code == 200:
                                    st.success("删除成功！")
                                    st.rerun()
                                else:
                                    st.error("删除失败！")
                            else:
                                st.session_state[f"confirm_del_{prompt['id']}"] = True
                                st.rerun()
        else:
            st.info("暂无提示词，请创建新提示词")

        st.markdown("---")
        if st.button("➕ 创建新提示词", use_container_width=True, type="primary"):
            st.session_state.edit_prompt_id = None
            st.session_state.show_prompt_editor = True
            st.rerun()

    with col_edit:
        st.subheader("✏️ 编辑提示词")

        # 检查是否要编辑现有提示词或创建新提示词
        edit_id = st.session_state.get("edit_prompt_id")

        if edit_id is not None or st.session_state.get("show_prompt_editor", False):
            # 获取提示词详情（如果是编辑模式）
            prompt_detail = None
            if edit_id:
                prompt_detail = api_get(f"/api/agent/prompts/{edit_id}")

            if prompt_detail:
                prompt_name = st.text_input("提示词名称", value=prompt_detail.get('prompt_name', ''), key="edit_name")
                prompt_type = st.selectbox(
                    "提示词类型",
                    options=["chat", "system", "analysis"],
                    index=["chat", "system", "analysis"].index(prompt_detail.get('prompt_type', 'chat')) if prompt_detail.get('prompt_type') in ['chat', 'system', 'analysis'] else 0,
                    key="edit_type"
                )
                description = st.text_input("描述说明", value=prompt_detail.get('description', ''), key="edit_desc")
                content = st.text_area(
                    "提示词内容",
                    value=prompt_detail.get('content', ''),
                    height=400,
                    key="edit_content",
                    help="可使用变量: {context} - 本地数据上下文, {query} - 用户问题, {history} - 对话历史"
                )
                is_active = st.checkbox("启用此提示词", value=prompt_detail.get('is_active', 1) == 1, key="edit_active")

                col_save1, col_cancel1 = st.columns(2)
                with col_save1:
                    if st.button("💾 保存修改", use_container_width=True, type="primary"):
                        # 更新提示词
                        update_data = {
                            "content": content,
                            "description": description if description else None,
                            "is_active": 1 if is_active else 0
                        }
                        response = requests.put(f"{API_BASE_URL}/api/agent/prompts/{edit_id}", params=update_data)
                        if response.status_code == 200:
                            st.success("保存成功！")
                            st.session_state.edit_prompt_id = None
                            st.rerun()
                        else:
                            st.error("保存失败！")
                with col_cancel1:
                    if st.button("❌ 取消", use_container_width=True):
                        st.session_state.edit_prompt_id = None
                        st.rerun()
            else:
                # 创建新提示词
                prompt_name = st.text_input("提示词名称", placeholder="例如: 智能对话主提示词", key="new_name")
                prompt_type = st.selectbox("提示词类型", options=["chat", "system", "analysis"], key="new_type")
                description = st.text_input("描述说明", placeholder="简单描述这个提示词的用途", key="new_desc")
                content = st.text_area(
                    "提示词内容",
                    placeholder="""你是一个专业的股票投资助手...

可用变量:
{context} - 用户的本地数据上下文
{query} - 用户的问题
{history} - 对话历史""",
                    height=400,
                    key="new_content"
                )
                is_active = st.checkbox("启用此提示词", value=True, key="new_active")

                col_save2, col_cancel2 = st.columns(2)
                with col_save2:
                    if st.button("💾 创建提示词", use_container_width=True, type="primary"):
                        if not prompt_name or not content:
                            st.warning("请填写提示词名称和内容！")
                        else:
                            # 创建提示词
                            create_data = {
                                "prompt_name": prompt_name,
                                "prompt_type": prompt_type,
                                "content": content,
                                "description": description if description else None,
                                "is_active": 1 if is_active else 0
                            }
                            response = requests.post(f"{API_BASE_URL}/api/agent/prompts", params=create_data)
                            if response.status_code == 200:
                                st.success("创建成功！")
                                st.session_state.show_prompt_editor = False
                                st.rerun()
                            else:
                                st.error("创建失败！")
                with col_cancel2:
                    if st.button("❌ 取消", use_container_width=True):
                        st.session_state.show_prompt_editor = False
                        st.rerun()
        else:
            st.info("👈 请从左侧选择一个提示词进行编辑，或创建新提示词")

            # 显示提示词使用说明
            with st.expander("📖 使用说明", expanded=False):
                st.markdown("""
                ### 提示词变量

                在提示词内容中，你可以使用以下变量：

                - **{context}** - 用户的本地数据上下文（股票、基本面、概念、操作记录）
                - **{query}** - 用户的问题
                - **{history}** - 对话历史

                ### 提示词类型

                - **chat** - 智能对话主提示词（最常用）
                - **system** - 系统级提示词
                - **analysis** - 分析类提示词

                ### 最佳实践

                1. 保持提示词简洁明确
                2. 充分利用本地数据上下文 {context}
                3. 指定AI的回答格式和风格
                4. 告诉AI如何处理未知情况
                """)


# ==================== 备忘录 ====================
elif st.session_state.current_page == "memo":
    st.header("📝 备忘录")

    # 初始化编辑状态
    if "edit_memo_id" not in st.session_state:
        st.session_state.edit_memo_id = None
    if "show_memo_editor" not in st.session_state:
        st.session_state.show_memo_editor = False

    # 左右分栏：左侧列表，右侧编辑
    col_memo_list, col_memo_edit = st.columns([1, 2])

    with col_memo_list:
        st.subheader("📋 备忘录列表")

        # 搜索框
        search_keyword = st.text_input("🔍 搜索备忘录", placeholder="输入关键词...", key="memo_search")

        # 获取所有备忘录
        memos_data = api_get("/api/memos")

        # 过滤备忘录
        filtered_memos = []
        if memos_data and memos_data.get("memos"):
            all_mememos = memos_data["memos"]
            if search_keyword:
                for memo in all_mememos:
                    if (search_keyword.lower() in memo.get("title", "").lower() or
                        search_keyword.lower() in memo.get("content", "").lower() or
                        search_keyword.lower() in memo.get("tags", "").lower()):
                        filtered_memos.append(memo)
            else:
                filtered_memos = all_mememos

        # 显示备忘录列表（置顶在前）
        if filtered_memos:
            # 分离置顶和普通备忘录
            pinned_memos = [m for m in filtered_memos if m.get("is_pinned") == 1]
            normal_memos = [m for m in filtered_memos if m.get("is_pinned") != 1]
            display_memos = pinned_memos + normal_memos

            for memo in display_memos:
                # 置顶标记
                pin_icon = "📌 " if memo.get("is_pinned") == 1 else ""

                # 从 HTML 中提取纯文本预览
                content_text = html_to_text(memo.get("content", ""))
                content_preview = content_text[:80] if len(content_text) > 80 else content_text
                if len(content_text) > 80:
                    content_preview += "..."

                with st.expander(f"{pin_icon}**{memo['title']}**", expanded=False):
                    # 显示内容预览
                    if content_preview:
                        st.caption(content_preview)

                    # 显示完整的 HTML 内容（如果包含富文本格式）
                    if "<" in memo.get("content", "") and ">" in memo.get("content", ""):
                        with st.expander("📄 查看完整内容", expanded=False):
                            st.markdown(memo.get("content", ""), unsafe_allow_html=True)

                    # 显示分类和标签
                    col_meta1, col_meta2 = st.columns(2)
                    with col_meta1:
                        if memo.get("category"):
                            st.caption(f"📁 {memo['category']}")
                    with col_meta2:
                        if memo.get("tags"):
                            st.caption(f"🏷️ {memo['tags']}")

                    st.caption(f"更新: {memo.get('updated_at', 'N/A')}")

                    # 操作按钮
                    btn_col1, btn_col2, btn_col3 = st.columns(3)
                    with btn_col1:
                        if st.button("✏️ 编辑", key=f"memo_edit_{memo['id']}", use_container_width=True):
                            st.session_state.edit_memo_id = memo['id']
                            st.rerun()
                    with btn_col2:
                        if st.button("📌" if memo.get("is_pinned") != 1 else "📍",
                                   key=f"memo_pin_{memo['id']}", use_container_width=True):
                            # 切换置顶状态
                            update_data = {"is_pinned": 1 if memo.get("is_pinned") != 1 else 0}
                            response = requests.put(f"{API_BASE_URL}/api/memos/{memo['id']}", params=update_data)
                            if response.status_code == 200:
                                st.rerun()
                    with btn_col3:
                        if st.button("🗑️", key=f"memo_del_{memo['id']}", use_container_width=True):
                            if st.session_state.get(f"confirm_memo_del_{memo['id']}", False):
                                response = requests.delete(f"{API_BASE_URL}/api/memos/{memo['id']}")
                                if response.status_code == 200:
                                    st.success("删除成功！")
                                    st.rerun()
                            else:
                                st.session_state[f"confirm_memo_del_{memo['id']}"] = True
                                st.rerun()
        else:
            st.info("暂无备忘录，点击下方按钮创建")

        st.markdown("---")
        if st.button("➕ 新建备忘录", use_container_width=True, type="primary"):
            st.session_state.edit_memo_id = None
            st.session_state.show_memo_editor = True
            st.rerun()

    with col_memo_edit:
        st.subheader("✏️ 编辑备忘录")

        # 检查是否要编辑现有备忘录或创建新备忘录
        edit_memo_id = st.session_state.get("edit_memo_id")

        if edit_memo_id is not None or st.session_state.get("show_memo_editor", False):
            # 获取备忘录详情（如果是编辑模式）
            memo_detail = None
            if edit_memo_id:
                memo_detail = api_get(f"/api/memos/{edit_memo_id}")

            if memo_detail:
                # 编辑现有备忘录
                memo_title = st.text_input("标题", value=memo_detail.get('title', ''), key="memo_edit_title")

                # 使用富文本编辑器
                st.markdown("###### 内容")
                content_value = memo_detail.get('content', '')
                try:
                    memo_content_html = st_quill(
                        value=content_value,
                        key=f"memo_edit_quill_{edit_memo_id}",
                        html=True
                    )
                except Exception as e:
                    # 如果富文本编辑器失败，回退到普通文本框
                    st.warning("富文本编辑器加载失败，使用普通文本框")
                    memo_content_html = st.text_area(
                        "内容",
                        value=content_value,
                        height=300,
                        key=f"memo_edit_content_{edit_memo_id}",
                        help="支持Markdown格式"
                    )

                st.caption("💡 提示：富文本编辑器支持表格、字体颜色、对齐方式等格式")

                memo_category = st.text_input("分类", value=memo_detail.get('category', ''), key="memo_edit_category",
                                             placeholder="例如：投资笔记、待办事项、灵感...")
                memo_tags = st.text_input("标签", value=memo_detail.get('tags', ''), key="memo_edit_tags",
                                         placeholder="用逗号分隔，例如：股票,研究,重要")

                # 提醒日期输入
                from datetime import datetime
                current_reminder = memo_detail.get('reminder_date')
                if current_reminder:
                    current_reminder_dt = datetime.fromisoformat(current_reminder)
                    default_reminder_date = current_reminder_dt.date()
                    default_reminder_time = current_reminder_dt.time()
                else:
                    default_reminder_date = None
                    default_reminder_time = "09:00"

                memo_reminder_date = st.date_input("提醒日期", value=default_reminder_date, key="memo_edit_reminder_date",
                                                  help="设置提醒日期，将在系统状态栏显示")
                memo_reminder_time = st.time_input("提醒时间", value=default_reminder_time, key="memo_edit_reminder_time")

                memo_is_pinned = st.checkbox("置顶", value=memo_detail.get('is_pinned') == 1, key="memo_edit_pinned")

                # AI功能按钮
                st.markdown("#### 🤖 AI辅助功能")
                ai_col1, ai_col2, ai_col3, ai_col4 = st.columns(4)

                with ai_col1:
                    if st.button("📝 摘要", key="ai_summarize", use_container_width=True):
                        with st.spinner("AI正在生成摘要..."):
                            response = requests.post(
                                f"{API_BASE_URL}/api/memos/{edit_memo_id}/ai-enhance",
                                params={"action": "summarize"}
                            )
                            if response.status_code == 200:
                                result = response.json()
                                st.success(result.get("result", "摘要生成成功！"))
                                st.rerun()

                with ai_col2:
                    if st.button("✨ 优化", key="ai_optimize", use_container_width=True):
                        with st.spinner("AI正在优化内容..."):
                            response = requests.post(
                                f"{API_BASE_URL}/api/memos/{edit_memo_id}/ai-enhance",
                                params={"action": "optimize"}
                            )
                            if response.status_code == 200:
                                result = response.json()
                                st.success(result.get("result", "优化成功！"))
                                st.rerun()

                with ai_col3:
                    if st.button("📖 扩写", key="ai_expand", use_container_width=True):
                        with st.spinner("AI正在扩写内容..."):
                            response = requests.post(
                                f"{API_BASE_URL}/api/memos/{edit_memo_id}/ai-enhance",
                                params={"action": "expand"}
                            )
                            if response.status_code == 200:
                                result = response.json()
                                st.success(result.get("result", "扩写成功！"))
                                st.rerun()

                with ai_col4:
                    if st.button("🎨 润色", key="ai_polish", use_container_width=True):
                        with st.spinner("AI正在润色内容..."):
                            response = requests.post(
                                f"{API_BASE_URL}/api/memos/{edit_memo_id}/ai-enhance",
                                params={"action": "polish"}
                            )
                            if response.status_code == 200:
                                result = response.json()
                                st.success(result.get("result", "润色成功！"))
                                st.rerun()

                # 保存和取消按钮
                memo_save_col1, memo_cancel_col1 = st.columns(2)
                with memo_save_col1:
                    if st.button("💾 保存修改", use_container_width=True, type="primary"):
                        # 组合日期和时间
                        reminder_date_str = None
                        if memo_reminder_date:
                            reminder_date_str = datetime.combine(memo_reminder_date, memo_reminder_time).isoformat()

                        update_data = {
                            "title": memo_title,
                            "content": memo_content_html,
                            "category": memo_category if memo_category else None,
                            "tags": memo_tags if memo_tags else None,
                            "is_pinned": 1 if memo_is_pinned else 0,
                            "reminder_date": reminder_date_str
                        }
                        response = requests.put(f"{API_BASE_URL}/api/memos/{edit_memo_id}", params=update_data)
                        if response.status_code == 200:
                            st.success("保存成功！")
                            st.session_state.edit_memo_id = None
                            st.rerun()
                        else:
                            st.error("保存失败！")
                with memo_cancel_col1:
                    if st.button("❌ 取消", use_container_width=True):
                        st.session_state.edit_memo_id = None
                        st.rerun()

            else:
                # 创建新备忘录
                st.markdown("##### 📝 新建备忘录")

                memo_title = st.text_input("标题", placeholder="输入备忘录标题...", key="memo_new_title")

                # 使用富文本编辑器
                st.markdown("###### 内容")
                try:
                    memo_content_html = st_quill(
                        value=st.session_state.get("memo_new_content_html", ""),
                        key="memo_new_quill",
                        html=True
                    )
                except Exception as e:
                    # 如果富文本编辑器失败，回退到普通文本框
                    st.warning("富文本编辑器加载失败，使用普通文本框")
                    memo_content_html = st.text_area(
                        "内容",
                        placeholder="在这里输入备忘录内容...",
                        height=300,
                        key="memo_new_content_fallback",
                        help="支持Markdown格式"
                    )

                st.caption("💡 提示：富文本编辑器支持表格、字体颜色、对齐方式等格式")

                memo_category = st.text_input("分类", placeholder="例如：投资笔记、待办事项...", key="memo_new_category")
                memo_tags = st.text_input("标签", placeholder="用逗号分隔，例如：股票,研究", key="memo_new_tags")
                memo_reminder_date = st.date_input("提醒日期", key="memo_new_reminder_date", help="设置提醒日期，将在系统状态栏显示")
                memo_reminder_time = st.time_input("提醒时间", value="09:00", key="memo_new_reminder_time")
                memo_is_pinned = st.checkbox("置顶此备忘录", key="memo_new_pinned")

                memo_save_col2, memo_cancel_col2 = st.columns(2)
                with memo_save_col2:
                    if st.button("💾 创建备忘录", use_container_width=True, type="primary"):
                        if not memo_title or not memo_content_html:
                            st.warning("请填写标题和内容！")
                        else:
                            # 组合日期和时间
                            from datetime import datetime
                            reminder_date_str = None
                            if memo_reminder_date:
                                reminder_date_str = datetime.combine(memo_reminder_date, memo_reminder_time).isoformat()

                            create_data = {
                                "title": memo_title,
                                "content": memo_content_html,
                                "category": memo_category if memo_category else None,
                                "tags": memo_tags if memo_tags else None,
                                "is_pinned": 1 if memo_is_pinned else 0,
                                "reminder_date": reminder_date_str
                            }
                            response = requests.post(f"{API_BASE_URL}/api/memos", params=create_data)
                            if response.status_code == 200:
                                st.success("创建成功！")
                                # 清空缓存
                                if "memo_new_content_html" in st.session_state:
                                    del st.session_state.memo_new_content_html
                                st.session_state.show_memo_editor = False
                                st.rerun()
                            else:
                                st.error("创建失败！")
                with memo_cancel_col2:
                    if st.button("❌ 取消", use_container_width=True):
                        st.session_state.show_memo_editor = False
                        st.rerun()
        else:
            st.info("👈 请从左侧选择一个备忘录进行编辑，或创建新备忘录")

            # 显示备忘录使用提示
            with st.expander("💡 使用提示", expanded=False):
                st.markdown("""
                ### 快捷功能

                - **📅 日期** - 插入当前日期标题
                - **✅ 待办** - 插入待办事项复选框
                - **🔢 序号** - 插入有序列表
                - **💡 重点** - 插入重点标记
                - **📊 表格** - 插入Markdown表格模板

                ### AI功能

                - **📝 摘要** - 自动生成内容摘要
                - **✨ 优化** - 优化内容结构和表达
                - **📖 扩写** - 扩展内容细节
                - **🎨 润色** - 润色文字表达

                ### 分类建议

                - 📊 **投资笔记** - 股票研究、分析记录
                - ⏰ **待办事项** - 需要跟进的任务
                - 💡 **灵感记录** - 突然想到的想法
                - 📖 **学习笔记** - 学习过程中的记录
                """)


# ==================== 页脚 ====================
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: gray;'>
        <small>AI股票智能体 v1.0 | Powered by 通义千问</small>
    </div>
    """,
    unsafe_allow_html=True
)
