"""
测试通义千问API密钥是否可用
"""
import os
import sys
from dotenv import load_dotenv
import dashscope
from dashscope import Generation

# 设置UTF-8编码
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 加载环境变量
load_dotenv()

api_key = os.getenv("DASHSCOPE_API_KEY")

print("=" * 50)
print("通义千问API密钥测试")
print("=" * 50)

if not api_key:
    print("[错误] 未找到 DASHSCOPE_API_KEY")
    print("请在 .env 文件中配置 API 密钥")
    exit(1)

print(f"[OK] API密钥已加载: {api_key[:10]}...{api_key[-4:]}")

# 设置API密钥
dashscope.api_key = api_key

# 测试调用
print("\n正在测试API调用...")

try:
    response = Generation.call(
        model="qwen-turbo",
        prompt="你好，请用一句话介绍你自己。",
        result_format='message'
    )

    if response.status_code == 200:
        answer = response.output.choices[0]['message']['content']
        print("\n[成功] API调用成功!")
        print(f"\nAI回答: {answer}")
    else:
        print(f"\n[失败] API调用失败: {response.status_code}")
        print(f"错误信息: {response.message}")

except Exception as e:
    print(f"\n[异常] 发生错误: {str(e)}")
    print("\n可能的原因:")
    print("1. API密钥无效或已过期")
    print("2. 网络连接问题")
    print("3. API服务暂时不可用")

print("\n" + "=" * 50)
