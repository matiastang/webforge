'''
Author: matiastang
Date: 2024-03-12 17:05:34
LastEditors: matiastang
LastEditTime: 2025-08-20 16:57:43
FilePath: /webforge/app/types/response/http_response.py
Description: http response
'''
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class Additional(BaseModel):
    """
    请求附加信息

    Args:
        BaseModel: 基类
    """

    time: str
    """时间字符串"""

    timestamp: float
    """时间戳"""


class HttpResponse(BaseModel):
    """
    http统一响应

    Args:
        BaseModel: 基类
    """

    code: int = Field(default=200)
    """响应码"""

    msg: str = Field(default="处理成功")
    """响应信息"""

    data: Any
    """响应数据"""

    additional: Additional
    """额外信息"""


def ResponseSuccess(data: Any) -> HttpResponse:
    """
    响应成功

    Args:
        data (Any): 信息

    Returns:
        HttpResponse: 成功响应内容
    """
    datetimeNow = datetime.now()
    currentTimestamp = datetimeNow.timestamp()
    # currentTime = datetimeNow.strftime("%Y-%m-%d %H:%M:%S")
    # 使用isoformat方法，得到包含微秒的ISO 8601格式的时间字符串
    currentTime = datetimeNow.isoformat()
    return HttpResponse(
        data=data,
        additional=Additional(
            time=currentTime,
            timestamp=currentTimestamp,
        ))


def ResponseFail(msg: str, *, data: Any = None, code: int = 500) -> HttpResponse:
    """
    响应失败

    Args:
        msg (str): 信息
        data (Any, optional): 数据. Defaults to None.
        code (int, optional): 代码. Defaults to 500.

    Returns:
        HttpResponse: 失败响应内容
    """
    datetimeNow = datetime.now()
    currentTimestamp = datetimeNow.timestamp()
    # currentTime = datetimeNow.strftime("%Y-%m-%d %H:%M:%S")
    # 使用isoformat方法，得到包含微秒的ISO 8601格式的时间字符串
    currentTime = datetimeNow.isoformat()
    return HttpResponse(
        code=code,
        msg=msg,
        data=data,
        additional=Additional(
            time=currentTime,
            timestamp=currentTimestamp,
        ))
