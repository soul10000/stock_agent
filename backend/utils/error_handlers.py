"""
全局异常处理器
用于统一处理应用中的异常，避免泄露敏感信息
"""
import logging
import traceback
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from typing import Union

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AppError(Exception):
    """应用基础异常类"""

    def __init__(self, message: str, code: str = "APP_ERROR", status_code: int = 500):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(self.message)


class ValidationError(AppError):
    """输入验证错误"""

    def __init__(self, message: str):
        super().__init__(message, code="VALIDATION_ERROR", status_code=422)


class NotFoundError(AppError):
    """资源未找到错误"""

    def __init__(self, message: str = "资源未找到"):
        super().__init__(message, code="NOT_FOUND", status_code=404)


class DatabaseError(AppError):
    """数据库操作错误"""

    def __init__(self, message: str = "数据库操作失败"):
        super().__init__(message, code="DATABASE_ERROR", status_code=500)


class ExternalServiceError(AppError):
    """外部服务调用错误（如AI API）"""

    def __init__(self, message: str = "外部服务调用失败"):
        super().__init__(message, code="EXTERNAL_SERVICE_ERROR", status_code=503)


def setup_error_handlers(app: FastAPI):
    """
    设置全局异常处理器

    Args:
        app: FastAPI 应用实例
    """

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError):
        """处理应用自定义异常"""
        logger.warning(f"AppError: {exc.code} - {exc.message}")
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "error": exc.code,
                "message": exc.message,
                "detail": exc.message
            }
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        """处理请求验证错误"""
        errors = []
        for error in exc.errors():
            field = ".".join(str(loc) for loc in error["loc"] if loc != "body")
            errors.append({
                "field": field,
                "message": error["msg"]
            })

        logger.warning(f"Validation error: {errors}")
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "success": False,
                "error": "VALIDATION_ERROR",
                "message": "请求参数验证失败",
                "detail": errors
            }
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_error_handler(request: Request, exc: SQLAlchemyError):
        """处理数据库异常"""
        logger.error(f"Database error: {str(exc)}", exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error": "DATABASE_ERROR",
                "message": "数据库操作失败，请稍后重试"
            }
        )

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError):
        """处理值错误"""
        logger.warning(f"ValueError: {str(exc)}")
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "success": False,
                "error": "INVALID_VALUE",
                "message": str(exc)
            }
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """处理所有未捕获的异常"""
        # 记录完整的异常堆栈
        logger.error(f"Unhandled exception: {type(exc).__name__} - {str(exc)}")
        logger.error(traceback.format_exc())

        # 返回通用错误信息，不泄露具体错误细节
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error": "INTERNAL_ERROR",
                "message": "服务器内部错误，请稍后重试"
            }
        )
