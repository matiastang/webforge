'''
Author: matiastang
Date: 2024-05-27 16:01:43
LastEditors: matiastang
LastEditTime: 2025-08-20 16:55:50
FilePath: /webforge/app/utils/uuid_util.py
Description: uuid
'''
import uuid


def get_uuid(not_line: bool = True) -> str:
    """
    获取uuid

    Args:
        not_line (bool, optional): 是否去掉了短横线. Defaults to True.

    Returns:
        str: uuid
    """
    id = str(uuid.uuid4())
    if not_line:
        return id.replace("-", "")
    return id
