"""统一业务异常与 HTTP 异常处理器（C 负责）。

前端 request.ts 直接读取 res.data 的错误字段，因此错误响应保持扁平：
    {"message": "...", "detail": "..."}
HTTP 状态码正确使用 400/404/413/415/422/500。
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class ApiError(Exception):
    """业务异常：status_code 为 HTTP 状态码，message 给前端展示。"""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


async def api_error_handler(request: Request, exc: ApiError):
    return JSONResponse(status_code=exc.status_code, content={"message": exc.message})


async def http_error_handler(request: Request, exc: StarletteHTTPException):
    message = exc.detail if isinstance(exc.detail, str) else "请求失败"
    return JSONResponse(status_code=exc.status_code, content={"message": message})


async def validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"message": "请求参数校验失败", "detail": exc.errors()})


def register_exception_handlers(app: FastAPI) -> None:
    """在 main.py 里调用，注册三种异常处理器。"""
    app.add_exception_handler(ApiError, api_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
