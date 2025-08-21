'''
Author: matiastang
Date: 2024-07-23 17:28:25
LastEditors: matiastang
LastEditTime: 2025-08-21 17:30:00
FilePath: /webforge/app/utils/oss_util.py
Description: 阿里云OSS工具类
'''
import io
import os
import traceback
from itertools import islice
from pathlib import Path
from typing import Optional, Union

import oss2
from fastapi import UploadFile
from loguru import logger
from oss2.credentials import EnvironmentVariableCredentialsProvider

from app.config import appSettings

OSS_ENDPOINT = appSettings.oss_endpoint
OSS_REGION = appSettings.oss_region
OSS_BUCKET_NAME = appSettings.oss_bucket_name

# 检查环境变量是否已设置
required_env_vars = ['OSS_ACCESS_KEY_ID', 'OSS_ACCESS_KEY_SECRET']
for var in required_env_vars:
    if var not in os.environ:
        logger.warning(f"Environment variable {var} is not set. OSS功能将不可用。")
        auth = None
    else:
        # 从环境变量中获取访问凭证
        auth = oss2.ProviderAuthV4(EnvironmentVariableCredentialsProvider())
        break
else:
    auth = None


def create_bucket(bucket) -> bool:
    try:
        bucket.create_bucket(oss2.models.BUCKET_ACL_PRIVATE)
        logger.info("Bucket created successfully")
        return True
    except oss2.exceptions.OssError as e:
        logger.error(f"Failed to create bucket: {e}")
        return False


def upload_file(bucket, object_name, data) -> bool:
    try:
        result = bucket.put_object(object_name, data)
        logger.info(f"File uploaded successfully to OSS: {object_name}, status code: {result.status}")
        return True
    except oss2.exceptions.OssError as e:
        logger.error(f"Failed to upload file: {e}")
        return False


def download_file(bucket, object_name):
    try:
        file_obj = bucket.get_object(object_name)
        content = file_obj.read().decode('utf-8')
        logger.info("File content:")
        logger.info(content)
        return content
    except oss2.exceptions.OssError as e:
        logger.error(f"Failed to download file: {e}")
        return False


def list_objects(bucket):
    try:
        objects = list(islice(oss2.ObjectIterator(bucket), 10))
        for obj in objects:
            logger.info(obj.key)
        return objects
    except oss2.exceptions.OssError as e:
        logger.error(f"Failed to list objects: {e}")
        return []


def delete_objects(bucket):
    try:
        objects = list(islice(oss2.ObjectIterator(bucket), 100))
        if objects:
            for obj in objects:
                bucket.delete_object(obj.key)
                logger.info(f"Deleted object: {obj.key}")
                return True
        else:
            logger.info("No objects to delete")
            return True
    except oss2.exceptions.OssError as e:
        logger.error(f"Failed to delete objects: {e}")
        return False


def delete_bucket(bucket):
    try:
        bucket.delete_bucket()
        logger.info("Bucket deleted successfully")
        return True
    except oss2.exceptions.OssError as e:
        logger.error(f"Failed to delete bucket: {e}")
        return False


def get_object_url(object_name: str, expires: int = 3600) -> Optional[str]:
    """
    获取文件预签名URL

    Args:
        object_name (str): 对象名称
        expires (int): 过期时间（秒），默认1小时

    Returns:
        str: 预签名URL，失败返回None
    """
    if not auth:
        logger.error("OSS认证未配置，无法生成预签名URL")
        return None

    try:
        bucket = oss2.Bucket(auth, OSS_ENDPOINT, OSS_BUCKET_NAME, region=OSS_REGION)
        # 生成预签名URL，设置slash_safe为True避免转义问题
        url: str = bucket.sign_url('GET', object_name, expires, slash_safe=True)
        logger.info(f'生成OSS预签名URL: {object_name}')
        return url
    except oss2.exceptions.OssError as e:
        logger.error(f"生成预签名URL失败: {e}")
        return None


async def save_oss_file(
    file_data: Union[UploadFile, bytes, str, io.BytesIO],
    object_name: str,
    bucket_name: str = OSS_BUCKET_NAME,
    content_type: Optional[str] = None
) -> dict:
    """
    保存文件到阿里云OSS

    参数:
        file_data: 文件数据，支持多种类型
        object_name: 存储对象名称
        bucket_name: 存储桶名称
        content_type: 内容类型

    返回:
        dict: 包含保存结果的字典
    """
    if not auth:
        return {
            "success": False,
            "message": "OSS认证未配置",
            "object_name": object_name,
            "bucket_name": bucket_name,
            "url": None
        }

    try:
        bucket = oss2.Bucket(auth, OSS_ENDPOINT, bucket_name, region=OSS_REGION)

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

        # 上传文件到OSS
        headers = {}
        if content_type:
            headers['Content-Type'] = content_type

        result = bucket.put_object(object_name, data_stream, headers=headers)

        # 生成访问URL（预签名URL，24小时有效）
        file_url = get_object_url(object_name, expires=86400)

        logger.info(f"文件上传成功到OSS: {bucket_name}/{object_name} ({length} 字节)")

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

    except oss2.exceptions.OssError as e:
        error_msg = f"OSS错误: {str(e)}"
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
        error_msg = f"保存文件到OSS失败: {str(e)}"
        logger.error(error_msg)
        logger.debug(traceback.format_exc())
        return {
            "success": False,
            "message": error_msg,
            "object_name": object_name,
            "bucket_name": bucket_name,
            "url": None
        }


def delete_oss_file(object_name: str, bucket_name: str = OSS_BUCKET_NAME) -> bool:
    """
    删除OSS中的文件

    参数:
        object_name: 对象名称
        bucket_name: 存储桶名称

    返回:
        bool: 删除是否成功
    """
    if not auth:
        logger.error("OSS认证未配置，无法删除文件")
        return False

    try:
        bucket = oss2.Bucket(auth, OSS_ENDPOINT, bucket_name, region=OSS_REGION)
        bucket.delete_object(object_name)
        logger.info(f"删除OSS文件成功: {bucket_name}/{object_name}")
        return True
    except oss2.exceptions.OssError as e:
        logger.error(f"删除OSS文件失败: {str(e)}")
        return False


def check_oss_connection() -> bool:
    """
    检查OSS连接状态

    返回:
        bool: 连接是否正常
    """
    if not auth:
        logger.error("OSS认证未配置")
        return False

    try:
        bucket = oss2.Bucket(auth, OSS_ENDPOINT, OSS_BUCKET_NAME, region=OSS_REGION)
        # 尝试列出对象来检查连接
        list(islice(oss2.ObjectIterator(bucket), 1))
        logger.info("OSS连接正常")
        return True
    except oss2.exceptions.OssError as e:
        logger.error(f"OSS连接失败: {str(e)}")
        return False
    except Exception as e:
        logger.error(f"OSS连接失败: {str(e)}")
        return False


# 主流程
if __name__ == '__main__':

    # 生成唯一的Bucket名称
    # bucket = oss2.Bucket(auth, OSS_ENDPOINT, OSS_BUCKET_NAME, region=OSS_REGION)

    # 1. 创建Bucket
    # create_bucket(bucket)
    # 2. 上传文件
    # upload_file(bucket, 'test/test-string-file', b'Hello OSS, this is a test string.')
    # # 3. 下载文件
    # download_file(bucket, 'test-string-file')
    # # 4. 列出Bucket中的对象
    # list_objects(bucket)
    # # 5. 删除Bucket中的对象
    # delete_objects(bucket)
    # # 6. 删除Bucket
    # delete_bucket(bucket)

    get_object_url('1744710861571_184cd5274bd947e2ba7f4d0542bac617.mp3')
