"""
简单的速率限制中间件
用于防止 API 被滥用
"""
import time
from collections import defaultdict
from fastapi import Request, HTTPException
from typing import Dict


class RateLimiter:
    """简单的速率限制器（基于内存）"""

    def __init__(self, requests_per_minute: int = 60, requests_per_hour: int = 1000):
        """
        初始化速率限制器

        Args:
            requests_per_minute: 每分钟允许的最大请求数
            requests_per_hour: 每小时允许的最大请求数
        """
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        # 存储每个IP的请求记录 {ip: [(timestamp, count), ...]}
        self.request_history: Dict[str, list] = defaultdict(list)
        # 清理过期记录的间隔（秒）
        self.cleanup_interval = 300  # 5分钟
        self.last_cleanup = time.time()

    def _cleanup_old_records(self):
        """清理过期的请求记录"""
        now = time.time()
        if now - self.last_cleanup < self.cleanup_interval:
            return

        cutoff_time_minute = now - 60  # 1分钟前
        cutoff_time_hour = now - 3600  # 1小时前

        for ip in list(self.request_history.keys()):
            # 只保留最近1小时的记录
            self.request_history[ip] = [
                (timestamp, count) for timestamp, count in self.request_history[ip]
                if timestamp > cutoff_time_hour
            ]
            # 如果没有记录了，删除这个IP
            if not self.request_history[ip]:
                del self.request_history[ip]

        self.last_cleanup = now

    def _get_client_ip(self, request: Request) -> str:
        """获取客户端IP地址"""
        # 尝试从 X-Forwarded-For 获取真实IP（通过代理）
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()

        # 尝试从 X-Real-IP 获取
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip.strip()

        # 使用直接连接的IP
        if request.client:
            return request.client.host

        return "unknown"

    def check_rate_limit(self, request: Request) -> None:
        """
        检查请求是否超过速率限制

        Args:
            request: FastAPI 请求对象

        Raises:
            HTTPException: 如果超过速率限制
        """
        self._cleanup_old_records()

        client_ip = self._get_client_ip(request)
        now = time.time()

        # 获取该IP的请求历史
        history = self.request_history[client_ip]

        # 统计最近1分钟的请求数
        minute_requests = sum(
            count for timestamp, count in history
            if timestamp > now - 60
        )

        # 统计最近1小时的请求数
        hour_requests = sum(count for timestamp, count in history)

        # 检查是否超过限制
        if minute_requests >= self.requests_per_minute:
            raise HTTPException(
                status_code=429,
                detail=f"请求过于频繁，请稍后再试。每分钟最多{self.requests_per_minute}次请求。"
            )

        if hour_requests >= self.requests_per_hour:
            raise HTTPException(
                status_code=429,
                detail=f"请求过于频繁，请稍后再试。每小时最多{self.requests_per_hour}次请求。"
            )

        # 记录这次请求
        history.append((now, 1))


# 全局速率限制器实例
rate_limiter = RateLimiter(requests_per_minute=60, requests_per_hour=1000)


async def rate_limit_middleware(request: Request, call_next):
    """
    FastAPI 中间件：速率限制

    Args:
        request: FastAPI 请求对象
        call_next: 下一个中间件或路由处理器

    Returns:
        响应对象
    """
    # 对某些路径跳过速率限制（如健康检查）
    skipped_paths = ["/", "/health", "/docs", "/openapi.json", "/redoc"]
    if request.url.path in skipped_paths:
        return await call_next(request)

    # 检查速率限制
    rate_limiter.check_rate_limit(request)

    # 继续处理请求
    response = await call_next(request)
    return response
