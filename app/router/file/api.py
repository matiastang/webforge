'''
Author: matiastang
Date: 2024-10-18 15:23:21
LastEditors: matiastang
LastEditTime: 2025-09-04 17:22:36
FilePath: /webforge/app/router/file/api.py
Description: 文件
'''
import datetime
import os
import urllib.parse
from datetime import timedelta
from enum import Enum

from fastapi import APIRouter, Body, File, Request, UploadFile
from fastapi.responses import FileResponse
from loguru import logger
from pydantic import BaseModel, Field

from app.config import appSettings
from app.types.response.http_response import HttpResponse, ResponseFail, ResponseSuccess
from app.utils.file_util import random_file_name, save_local_file
from app.utils.minio_util import check_minio_connection, get_presigned_url, save_minio_file
from app.utils.oss_util import auth as oss_auth
from app.utils.oss_util import get_object_url, save_oss_file

APP_ENV = appSettings.app_env


SAVE_FILE_DIR = appSettings.save_file_dir

OSS_ENDPOINT = appSettings.oss_endpoint
OSS_REGION = appSettings.oss_region
OSS_BUCKET_NAME = appSettings.oss_bucket_name

MINIO_ENDPOINT = appSettings.minio_endpoint
MINIO_BUCKET_NAME = appSettings.minio_bucket_name


class StorageType(str, Enum):
    """
    存储类型枚举类，用于定义支持的存储类型
    """
    LOCAL = "local"
    MINIO = "minio"
    OSS = "oss"


router = APIRouter(
    prefix="/api/file",
    tags=["api_file"],
)


@router.post('/upload')
async def upload_file(
    storageType: StorageType = Body(default=StorageType.LOCAL, description="存储类型"),
    storagePath: str | None = Body(default=None, description="存储路径（可选）"),
    file: UploadFile = File(...),
    *,
    request: Request,
) -> HttpResponse:
    """
    上传文件到指定存储后端

    Args:
        request (Request): 请求
        storageType (StorageType): 存储类型 - local/oss/minio
        storagePath (str | None): 存储路径（可选）
        file (UploadFile): 上传的文件

    Returns:
        HttpResponse: 响应，包含访问URL和过期时间（对于OSS和MinIO）
    """
    request_id: str = request.state.request_id

    # 验证文件
    if not file or not file.filename:
        return ResponseFail('未提供有效文件', code=400)

    body_file_name = file.filename
    _, file_ext = os.path.splitext(body_file_name)
    file_content_type = file.content_type

    # 生成文件名
    file_name = random_file_name(file_ext.lstrip('.'), None)

    logger.info(f"{request_id}: 开始上传文件 {body_file_name} 到 {storageType} 存储")

    try:
        if storageType == StorageType.LOCAL:
            # 构建本地存储路径：自定义路径或默认根目录
            if storagePath:
                # 有自定义路径时，构建完整的文件路径
                local_file_path = f"{storagePath.rstrip('/')}/{file_name}"
            else:
                # 没有自定义路径时，直接使用文件名
                local_file_path = file_name

            status = await save_local_file(file, local_file_path, file_content_type)
            if not status:
                return ResponseFail("本地保存文件失败", code=500)

            # 返回本地文件的API访问地址
            file_stream_url = f"/api/file/stream/{local_file_path}"
            return ResponseSuccess({
                "url": file_stream_url
            })

        elif storageType == StorageType.OSS:
            # 构建存储路径：自定义路径或默认路径
            object_name = f"{storagePath.rstrip('/')}/{file_name}" if storagePath else file_name

            # 读取文件内容
            file_content = await file.read()
            result = await save_oss_file(file_content, object_name, content_type=file_content_type)
            if not result.get("success"):
                return ResponseFail(f"OSS保存文件失败: {result.get('message', '未知错误')}", code=500)

            # 生成12小时有效期的预签名URL (43200秒 = 12小时)
            presigned_url = get_object_url(object_name, expires=43200)
            if not presigned_url:
                return ResponseFail("生成临时访问链接失败", code=500)

            # 计算过期时间戳（当前时间 + 12小时）
            expires_timestamp = int(datetime.datetime.now().timestamp()) + 43200

            return ResponseSuccess({
                "url": presigned_url,
                "expires_at": expires_timestamp
            })

        elif storageType == StorageType.MINIO:
            # 构建存储路径：自定义路径或默认路径
            object_name = f"{storagePath.rstrip('/')}/{file_name}" if storagePath else file_name

            result = await save_minio_file(file, object_name, content_type=file_content_type)
            if not result.get("success"):
                return ResponseFail(f"MinIO保存文件失败: {result.get('message', '未知错误')}", code=500)

            # 生成12小时有效期的预签名URL
            presigned_url = get_presigned_url(object_name, expires=timedelta(hours=12))
            if not presigned_url:
                return ResponseFail("生成临时访问链接失败", code=500)

            # 计算过期时间戳（当前时间 + 12小时）
            expires_timestamp = int(datetime.datetime.now().timestamp()) + 43200

            return ResponseSuccess({
                "url": presigned_url,
                "expires_at": expires_timestamp
            })

    except Exception as e:
        logger.error(f"{request_id}: 文件上传失败: {str(e)}")
        return ResponseFail(f'文件上传失败: {str(e)}')


class DeleteFileBody(BaseModel):
    """
    删除文件请求体模型
    支持通过文件路径删除本地保存的文件（可包含子目录）
    """
    file_path: str = Field(description='要删除的文件路径（可包含子目录）')


@router.post('/delete')
async def delete_file(body: DeleteFileBody, *, request: Request) -> HttpResponse:
    """
    删除本地保存的文件，支持子目录路径

    Args:
        body (DeleteFileBody): 请求体，包含要删除的文件路径
        request (Request): 请求

    Returns:
        HttpResponse: 响应
    """
    request_id: str = request.state.request_id
    file_path_param = body.file_path

    try:
        # URL解码文件路径（虽然删除接口通常不需要，但为了一致性）
        decoded_file_path = urllib.parse.unquote(file_path_param)
        logger.info(f"{request_id}：删除文件路径: {file_path_param} -> 解码后: {decoded_file_path}")

        # 构建文件完整路径
        full_file_path = os.path.join(SAVE_FILE_DIR, decoded_file_path)

        # 检查文件是否存在
        if not os.path.exists(full_file_path):
            logger.warning(f"{request_id}：要删除的文件不存在: {decoded_file_path}")
            return ResponseFail(f"文件不存在: {decoded_file_path}", code=404)

        # 安全检查：确保文件路径在指定目录内，防止路径遍历攻击
        real_file_path = os.path.realpath(full_file_path)
        real_save_dir = os.path.realpath(SAVE_FILE_DIR)

        if not real_file_path.startswith(real_save_dir):
            logger.error(f"{request_id}：非法文件路径访问尝试: {decoded_file_path}")
            return ResponseFail("非法的文件路径", code=400)

        # 删除文件
        os.remove(full_file_path)
        logger.info(f"{request_id}：成功删除文件: {decoded_file_path}")

        return ResponseSuccess({
            "message": "文件删除成功",
            "file_path": decoded_file_path
        })

    except PermissionError:
        logger.error(f"{request_id}：删除文件权限不足: {decoded_file_path}")
        return ResponseFail("删除文件权限不足", code=403)
    except OSError as e:
        logger.error(f"{request_id}：删除文件系统错误: {decoded_file_path}, 错误: {str(e)}")
        return ResponseFail(f"文件系统错误: {str(e)}", code=500)
    except Exception as e:
        logger.error(f"{request_id}：删除文件未知错误: {decoded_file_path}, 错误: {str(e)}")
        return ResponseFail(f"删除文件失败: {str(e)}", code=500)


@router.get("/stream/{file_path:path}")
def get_file_stream(file_path: str, request: Request) -> HttpResponse:
    """
    获取文件流，支持子目录路径

    Args:
        file_path (str): 文件路径（可包含子目录）
        request (Request): 请求信息

    Returns:
        Union[FileResponse, HttpResponse]: 成功时返回文件响应，失败时返回错误响应
    """

    request_id: str = request.state.request_id

    # URL解码文件路径
    decoded_file_path = urllib.parse.unquote(file_path)
    logger.info(f"{request_id}：请求文件路径: {file_path} -> 解码后: {decoded_file_path}")

    # 构建完整文件路径
    full_file_path = os.path.join(SAVE_FILE_DIR, decoded_file_path)

    # 安全检查：确保文件路径在指定目录内，防止路径遍历攻击
    real_file_path = os.path.realpath(full_file_path)
    real_save_dir = os.path.realpath(SAVE_FILE_DIR)

    if not real_file_path.startswith(real_save_dir):
        logger.error(f"{request_id}：非法文件路径访问尝试: {decoded_file_path}")
        return ResponseFail("非法的文件路径", code=400)

    # 检查文件是否存在
    if not os.path.exists(full_file_path):
        logger.error(f"{request_id}：文件{decoded_file_path}不存在")
        return ResponseFail("文件不存在", code=404)

    # 提取文件名用于下载
    file_name = os.path.basename(decoded_file_path)
    return FileResponse(path=full_file_path, filename=file_name, media_type='application/octet-stream')


@router.get('/storage/status')
async def get_storage_status(*, request: Request) -> HttpResponse:
    """
    获取各存储后端的状态信息

    Args:
        request (Request): 请求

    Returns:
        HttpResponse: 存储状态信息
    """
    request_id: str = request.state.request_id
    logger.info(f"{request_id}: 检查存储状态")

    storage_status = {
        'local': {
            'available': True,
            'path': SAVE_FILE_DIR,
            'writable': os.access(SAVE_FILE_DIR, os.W_OK) if os.path.exists(SAVE_FILE_DIR) else False
        },
        'oss': {
            'available': bool(OSS_ENDPOINT and OSS_BUCKET_NAME and oss_auth),
            'endpoint': OSS_ENDPOINT,
            'bucket': OSS_BUCKET_NAME,
            'region': OSS_REGION
        },
        'minio': {
            'available': check_minio_connection(),
            'endpoint': MINIO_ENDPOINT,
            'bucket': MINIO_BUCKET_NAME
        }
    }

    return ResponseSuccess({
        'message': '存储状态获取成功',
        'storage_backends': storage_status,
        'supported_types': [e.value for e in StorageType]
    })
