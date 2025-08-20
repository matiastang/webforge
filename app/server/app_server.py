'''
Author: matiastang
Date: 2024-03-29 14:53:01
LastEditors: matiastang
LastEditTime: 2025-08-20 17:08:49
FilePath: /webforge/app/server/app_server.py
Description: FastAPI单例
'''
import os
from contextlib import asynccontextmanager

from loguru import logger

from app.config import appSettings

from .app_fastapi import AppFastAPI

APP_NAME = appSettings.app_name


@asynccontextmanager
async def lifespan(app: AppFastAPI):
    # 项目基本路径
    app.project_base_dir = os.path.dirname(os.path.abspath(__file__)).replace('/app/server', '')
    # 日志
    logger.add("logs/log_{time:YYYY-MM-DD}.log", rotation="00:00", retention="7 days", level="INFO")
    logger.info('<<<<<< App start <<<<<<')
    # MARK: - 挂载redis、MySQL连接池等
    yield
    # 关闭redis、连接池等
    logger.info('>>>>>> App end >>>>>>')


class AppSingleton:
    _instance = None

    @staticmethod
    def get_instance() -> AppFastAPI:
        if not AppSingleton._instance:
            AppSingleton._instance = AppFastAPI(redoc_url=None, title=APP_NAME, lifespan=lifespan)
        return AppSingleton._instance


def get_app_server() -> AppFastAPI:
    return AppSingleton.get_instance()
