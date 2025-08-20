'''
Author: matiastang
Date: 2024-07-11 11:04:18
LastEditors: matiastang
LastEditTime: 2025-08-20 16:57:37
FilePath: /webforge/app/utils/check.py
Description: 校验函数
'''
import re


def check_uuid(uuid: str, *, not_line: bool = True) -> bool:
    """
    校验uuid格式（去掉了短横线）

    Args:
        uuid (str): uuid字符串
        not_line (bool, optional): 是否去掉了短横线. Defaults to True.

    Returns:
        bool: uuid格式是否正确
    """
    line_pattern = r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
    pattern = r'^[0-9a-fA-F]{32}$' if not_line else line_pattern
    return re.match(pattern, uuid) is not None


def check_request_id(id: str) -> bool:
    """
    校验 request_id格式

    Args:
        id (str): 请求ID

    Returns:
        bool: 校验结果
    """
    return check_uuid(id)


def check_request_token(token: str) -> bool:
    """
    校验token格式

    Args:
        token (str): token

    Returns:
        bool: 校验结果
    """
    if token.startswith('Bearer '):
        return check_uuid(token[7:])
    return check_uuid(id)
