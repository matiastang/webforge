'''
Author: matiastang
Date: 2024-03-13 16:12:14
LastEditors: matiastang
LastEditTime: 2025-08-20 16:59:37
FilePath: /webforge/app/config/app_config.py
Description: app_config
'''
from pydantic_settings import BaseSettings


class AppConfigSettings(BaseSettings):
    """
    app配置相关
    """

    # -------- 应用配置 --------
    app_version: str = "v1.0.0"
    app_env: str = "dev"
    app_name: str = "ZHIPUAI_TEST"
    app_host: str = "127.0.0.1"
    app_port: int = 8080
    app_debug: bool = False
    app_reload: bool = False
