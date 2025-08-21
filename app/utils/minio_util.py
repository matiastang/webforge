'''
Author: matiastang
Date: 2025-08-21 16:30:00
LastEditors: matiastang
LastEditTime: 2025-08-21 16:30:00
FilePath: /webforge/app/utils/minio_util.py
Description: MinIO工具类
'''
import io
import traceback
from datetime import timedelta
from pathlib import Path
from typing import Optional, Union

from fastapi import UploadFile
from loguru import logger
from minio import Minio
from minio.error import S3Error

from app.config import appSettings

# MinIO配置
MINIO_ENDPOINT = appSettings.minio_endpoint
MINIO_ACCESS_KEY = appSettings.minio_access_key
MINIO_SECRET_KEY = appSettings.minio_secret_key
MINIO_BUCKET_NAME = appSettings.minio_bucket_name
MINIO_SECURE = appSettings.minio_secure


class MinIOClient:
    """MinIO客户端单例"""
    _instance = None
    _client = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, '_initialized'):
            self._client = Minio(
                MINIO_ENDPOINT,
                access_key=MINIO_ACCESS_KEY,
                secret_key=MINIO_SECRET_KEY,
                secure=MINIO_SECURE
            )
            self._initialized = True

    @property
    def client(self) -> Minio:
        """获取MinIO客户端"""
        return self._client

    def ensure_bucket_exists(self, bucket_name: str = MINIO_BUCKET_NAME) -> bool:
        """确保存储桶存在"""
        try:
            if not self._client.bucket_exists(bucket_name):
                self._client.make_bucket(bucket_name)
                logger.info(f"创建MinIO存储桶: {bucket_name}")
            return True
        except S3Error as e:
            logger.error(f"MinIO存储桶操作失败: {str(e)}")
            return False


def get_minio_client() -> Minio:
    """获取MinIO客户端实例"""
    return MinIOClient().client


async def save_minio_file(
    file_data: Union[UploadFile, bytes, str, io.BytesIO],
    object_name: str,
    bucket_name: str = MINIO_BUCKET_NAME,
    content_type: Optional[str] = None
) -> dict:
    """
    保存文件到MinIO

    参数:
        file_data: 文件数据，支持多种类型
        object_name: 存储对象名称
        bucket_name: 存储桶名称
        content_type: 内容类型

    返回:
        dict: 包含保存结果的字典
    """
    try:
        client = get_minio_client()
        minio_client = MinIOClient()

        # 确保存储桶存在
        if not minio_client.ensure_bucket_exists(bucket_name):
            return {
                "success": False,
                "message": "存储桶创建或检查失败",
                "object_name": object_name,
                "bucket_name": bucket_name,
                "url": None
            }

        # 处理不同类型的文件数据
        if isinstance(file_data, UploadFile):
            # FastAPI UploadFile
            content_type = content_type or file_data.content_type
            await file_data.seek(0)  # 重置文件指针
            file_content = await file_data.read()
            data_stream = io.BytesIO(file_content)
            length = len(file_content)

        elif isinstance(file_data, bytes):
            # 字节数据
            data_stream = io.BytesIO(file_data)
            length = len(file_data)

        elif isinstance(file_data, str) and Path(file_data).exists():
            # 文件路径
            file_path = Path(file_data)
            with open(file_path, 'rb') as f:
                file_content = f.read()
            data_stream = io.BytesIO(file_content)
            length = len(file_content)
            # 根据文件扩展名推断内容类型
            if not content_type:
                ext = file_path.suffix.lower()
                content_type_map = {
                    '.pdf': 'application/pdf',
                    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                    '.doc': 'application/msword',
                    '.jpg': 'image/jpeg',
                    '.jpeg': 'image/jpeg',
                    '.png': 'image/png',
                    '.gif': 'image/gif',
                    '.txt': 'text/plain'
                }
                content_type = content_type_map.get(ext, 'application/octet-stream')

        elif isinstance(file_data, io.BytesIO):
            # BytesIO对象
            data_stream = file_data
            data_stream.seek(0, 2)  # 移动到末尾
            length = data_stream.tell()
            data_stream.seek(0)  # 重置到开头

        else:
            return {
                "success": False,
                "message": f"不支持的文件数据类型: {type(file_data)}",
                "object_name": object_name,
                "bucket_name": bucket_name,
                "url": None
            }

        # 上传文件到MinIO
        result = client.put_object(
            bucket_name=bucket_name,
            object_name=object_name,
            data=data_stream,
            length=length,
            content_type=content_type
        )

        # 生成访问URL
        file_url = f"http://{MINIO_ENDPOINT}/{bucket_name}/{object_name}"

        logger.info(f"文件上传成功到MinIO: {bucket_name}/{object_name} ({length} 字节)")

        return {
            "success": True,
            "message": "文件上传成功",
            "object_name": object_name,
            "bucket_name": bucket_name,
            "url": file_url,
            "size": length,
            "content_type": content_type,
            "etag": result.etag
        }

    except S3Error as e:
        error_msg = f"MinIO S3错误: {str(e)}"
        logger.error(error_msg)
        logger.debug(traceback.format_exc())
        return {
            "success": False,
            "message": error_msg,
            "object_name": object_name,
            "bucket_name": bucket_name,
            "url": None
        }

    except Exception as e:
        error_msg = f"保存文件到MinIO失败: {str(e)}"
        logger.error(error_msg)
        logger.debug(traceback.format_exc())
        return {
            "success": False,
            "message": error_msg,
            "object_name": object_name,
            "bucket_name": bucket_name,
            "url": None
        }


def get_presigned_url(
    object_name: str,
    bucket_name: str = MINIO_BUCKET_NAME,
    expires: timedelta = timedelta(hours=1)
) -> Optional[str]:
    """
    获取预签名URL

    参数:
        object_name: 对象名称
        bucket_name: 存储桶名称
        expires: 过期时间

    返回:
        str: 预签名URL，失败时返回None
    """
    try:
        client = get_minio_client()
        url = client.presigned_get_object(bucket_name, object_name, expires=expires)
        return url
    except S3Error as e:
        logger.error(f"生成预签名URL失败: {str(e)}")
        return None


def delete_minio_file(object_name: str, bucket_name: str = MINIO_BUCKET_NAME) -> bool:
    """
    删除MinIO中的文件

    参数:
        object_name: 对象名称
        bucket_name: 存储桶名称

    返回:
        bool: 删除是否成功
    """
    try:
        client = get_minio_client()
        client.remove_object(bucket_name, object_name)
        logger.info(f"删除MinIO文件成功: {bucket_name}/{object_name}")
        return True
    except S3Error as e:
        logger.error(f"删除MinIO文件失败: {str(e)}")
        return False


def list_minio_files(
    bucket_name: str = MINIO_BUCKET_NAME,
    prefix: str = "",
    recursive: bool = True
) -> list:
    """
    列出MinIO中的文件

    参数:
        bucket_name: 存储桶名称
        prefix: 前缀过滤
        recursive: 是否递归

    返回:
        list: 文件对象列表
    """
    try:
        client = get_minio_client()
        objects = client.list_objects(bucket_name, prefix=prefix, recursive=recursive)
        return [obj for obj in objects]
    except S3Error as e:
        logger.error(f"列出MinIO文件失败: {str(e)}")
        return []


def check_minio_connection() -> bool:
    """
    检查MinIO连接状态

    返回:
        bool: 连接是否正常
    """
    try:
        client = get_minio_client()
        # 尝试列出存储桶来检查连接
        buckets = list(client.list_buckets())
        logger.info(f"MinIO连接正常，发现 {len(buckets)} 个存储桶")
        return True
    except Exception as e:
        logger.error(f"MinIO连接失败: {str(e)}")
        return False
