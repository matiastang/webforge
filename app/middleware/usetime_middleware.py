'''
Author: matiastang
Date: 2024-03-13 14:02:07
LastEditors: matiastang
LastEditTime: 2025-08-20 16:58:32
FilePath: /webforge/app/middleware/usetime_middleware.py
Description: 耗时中间件
'''
import time

from fastapi import Request
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response


class UseTimeMiddleware(BaseHTTPMiddleware):
    """ 计算耗时中间件 """

    def __init__(self, app):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next) -> Response:
        """
        请求耗时

        Args:
            request (Request): 请求
            call_next (_type_): next call

        Returns:
            Response: 响应
        """
        start_time = time.time()
        result = await call_next(request)
        process_time = time.time() - start_time
        result.headers["X-Process-Time"] = str(process_time)
        logger.info(f"Request: {request.method} {request.url.path} 耗时: {process_time} 秒")
        return result
