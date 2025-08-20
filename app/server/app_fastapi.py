'''
Author: matiastang
Date: 2024-03-29 15:13:20
LastEditors: matiastang
LastEditTime: 2025-08-20 17:08:41
FilePath: /webforge/app/server/app_fastapi.py
Description: 扩展FastAPI
'''
from fastapi import FastAPI


class AppFastAPI(FastAPI):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 在这里可以添加初始化代码，比如设置全局变量、中间件等
        # self.custom_attribute = "This is a custom attribute"

    # 你可以添加更多的自定义方法或属性
    # 项目路径
    project_base_dir: str = ''
