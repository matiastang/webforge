'''
Author: matiastang
Date: 2024-03-12 18:17:54
LastEditors: matiastang
LastEditTime: 2025-08-21 14:48:38
FilePath: /webforge/app/router/__init__.py
Description: router
'''
from .convert import url_convert as convert_api
from .file import api as file_api

# 定义路由列表
RegisterRouterList = [
    convert_api,
    file_api,
]
