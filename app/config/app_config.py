'''
Author: matiastang
Date: 2024-03-13 16:12:14
LastEditors: matiastang
LastEditTime: 2025-08-21 14:46:24
FilePath: /webforge/app/config/app_config.py
Description: app_config
'''
from pydantic_settings import BaseSettings


class AppConfigSettings(BaseSettings):
    """
    app配置相关
    """

    # -------- 应用配置 --------
    app_version: str = "v0.0.12"
    app_env: str = "dev"
    app_name: str = "WEBFORGE"
    app_host: str = "127.0.0.1"
    app_port: int = 8080
    app_debug: bool = False
    app_reload: bool = False

    # -------- 文件上传文件夹 --------
    save_file_dir: str = ''

    # -------- 阿里云OSS配置 --------
    oss_access_key_id: str = ""
    oss_access_key_secret: str = ""
    oss_endpoint: str = ""
    oss_bucket_name: str = ""
    oss_region: str = ""

    # -------- MinIO配置 --------
    minio_endpoint: str = "127.0.0.1:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket_name: str = "default"
    minio_secure: bool = False
