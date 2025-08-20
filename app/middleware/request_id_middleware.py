'''
Author: matiastang
Date: 2024-05-30 14:56:02
LastEditors: matiastang
LastEditTime: 2025-08-20 16:58:45
FilePath: /webforge/app/middleware/request_id_middleware.py
Description: 请求ID中间件
'''
from fastapi import Request
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.utils.uuid_util import get_uuid


class RequestIdMiddleware(BaseHTTPMiddleware):
    """ 请求ID中间件 """

    def __init__(self, app):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next) -> Response:
        """
        添加请求ID到请求上下文

        Args:
            request (Request): 请求
            call_next : next call

        Returns:
            Response: 响应
        """
        before_request_id = request.headers.get("X-Request-Id", '')
        request_id = before_request_id or get_uuid()
        logger.info(f"Request Id: {request_id}")
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-Id"] = request_id
        return response
