'''
Author: matiastang
Date: 2024-10-18 15:23:21
LastEditors: matiastang
LastEditTime: 2025-08-21 16:09:47
FilePath: /webforge/app/utils/file_util.py
Description: 文件
'''
import datetime
import random
import traceback
from pathlib import Path
from typing import Optional, Union

import aiofiles
import oss2
from fastapi import UploadFile
from loguru import logger

from app.config import appSettings
from app.utils.oss_util import auth, upload_file

APP_ENV = appSettings.app_env


SAVE_FILE_DIR = appSettings.save_file_dir

OSS_ENDPOINT = appSettings.oss_endpoint
OSS_REGION = appSettings.oss_region
OSS_BUCKET_NAME = appSettings.oss_bucket_name


def random_file_name(ext: str, name: str | None = None) -> str:
    """
    生成随机文件名

    Args:
        ext (str): 文件扩展名
        name (str | None, optional): 文件名. Defaults to None.

    Returns:
        str: 随机文件名
    """
    if name:
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
        file_name = f"{name}-{timestamp}.{ext}"
        return file_name
    else:
        timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
        file_name = f"{timestamp}{random.randint(10 ** 9, 10 ** 10 - 1)}.{ext}"
        return file_name


# async def save_local_file(file: UploadFile, save_name: str) -> bool:
#     """
#     保存文件到本地

#     Args:
#         file (UploadFile): 文件信息
#         local_name (str): 保存文件的名称

#     Returns:
#         bool: 是否成功
#     """
#     try:
#         # 构建安全保存路径
#         # safe_filename = Path(file.filename).name  # 防止路径遍历攻击
#         save_path = os.path.join(UPLOAD_FILE_DIR, save_name)

#         # 异步保存文件
#         async with aiofiles.open(save_path, "wb") as f:
#             while chunk := await file.read(1024 * 1024):  # 分块读取（1MB/块）
#                 await f.write(chunk)
#         return True
#     except Exception as err:

#         logger.info(str(err))
#         err_trace_msg = traceback.format_exc()
#         logger.error(err_trace_msg)

#         logger.warning("保存文件错误")

#         return False


async def save_remote_file(file: UploadFile, save_name: str) -> bool:
    """
    保存文件到远程（OSS）

    Args:
        bucket_name (str): 保存文件的名称
        request_id (str): 请求ID

    Returns:
        bool: 是否成功
    """
    try:
        # 获取Bucket名称
        bucket_name = OSS_BUCKET_NAME
        # 创建Bucket
        bucket = oss2.Bucket(auth, OSS_ENDPOINT, bucket_name, region=OSS_REGION)
        # 上传文件
        file_path = f"test/{save_name}"
        status = upload_file(bucket, file_path, file.file)
        return status
    except Exception as err:

        logger.info(str(err))
        err_trace_msg = traceback.format_exc()
        logger.error(err_trace_msg)

        logger.warning("保存文件到远程错误")

        return False


async def save_local_file(
    file: Union[UploadFile, bytes, str],
    save_name: str,
    content_type: Optional[str] = None
) -> bool:
    """
    保存文件到本地，支持多种输入类型

    参数:
        file (Union[UploadFile, bytes, str]): 文件数据，支持:
            - FastAPI UploadFile
            - 字节数据 (bytes)
            - 文件路径字符串 (用于复制文件)
        save_name (str): 保存文件的名称
        content_type (str, optional): 手动指定内容类型，当输入是字节时有用

    返回:
        bool: 是否保存成功
    """
    try:
        # 确保保存目录存在
        save_path = Path(SAVE_FILE_DIR) / save_name  # 构建完整路径
        save_path.parent.mkdir(parents=True, exist_ok=True)  # 创建父目录

        # 处理不同类型的输入
        if isinstance(file, UploadFile):
            # 处理 UploadFile 类型
            return await _save_upload_file(file, save_path)

        elif isinstance(file, bytes):
            # 处理字节数据
            return await _save_bytes(file, save_path, content_type)

        elif isinstance(file, str) and Path(file).exists():
            # 处理文件路径（复制文件）
            return await _copy_file(file, save_path)

        else:
            logger.error(f"不支持的输入类型: {type(file)}")
            return False

    except Exception as err:
        logger.error(f"保存文件错误: {str(err)}")
        logger.debug(traceback.format_exc())
        return False


async def _save_upload_file(upload_file: UploadFile, save_path: Path) -> bool:
    """保存 UploadFile 到本地"""
    try:
        # 分块异步写入
        async with aiofiles.open(save_path, "wb") as f:
            while chunk := await upload_file.read(1024 * 1024):  # 1MB/块
                await f.write(chunk)

        logger.info(f"成功保存上传文件: {save_path.name} ({save_path.stat().st_size} 字节)")
        return True
    finally:
        await upload_file.seek(0)  # 重置文件指针以便后续使用


async def _save_bytes(data: bytes, save_path: Path, content_type: Optional[str] = None) -> bool:
    """保存字节数据到本地"""
    try:
        async with aiofiles.open(save_path, "wb") as f:
            await f.write(data)

        # 记录文件类型信息
        file_type = content_type or "字节数据"
        logger.info(f"成功保存{file_type}: {save_path.name} ({len(data)} 字节)")
        return True
    except Exception as e:
        logger.error(f"保存字节数据失败: {str(e)}")
        return False


async def _copy_file(src_path: str, dest_path: Path) -> bool:
    """复制文件到新位置"""
    try:
        # 使用 aiofiles 异步复制
        async with aiofiles.open(src_path, "rb") as src, \
                aiofiles.open(dest_path, "wb") as dest:
            while chunk := await src.read(1024 * 1024):  # 1MB/块
                await dest.write(chunk)

        logger.info(f"成功复制文件: {src_path} → {dest_path}")
        return True
    except Exception as e:
        logger.error(f"复制文件失败: {str(e)}")
        return False
