'''
Author: matiastang
Date: 2024-10-18 15:23:21
LastEditors: matiastang
LastEditTime: 2025-09-04 16:49:48
FilePath: /webforge/app/router/file/api.py
Description: 文件
'''
import os
import time
import urllib.parse
from typing import Optional, Union

from fastapi import APIRouter, Body, File, Request, UploadFile
from fastapi.responses import FileResponse
from loguru import logger
from pydantic import BaseModel, Field

from app.config import appSettings
from app.types.response.http_response import HttpResponse, ResponseFail, ResponseSuccess
from app.utils.file_util import save_local_file, save_remote_file
from app.utils.uuid_util import get_uuid

APP_ENV = appSettings.app_env


SAVE_FILE_DIR = appSettings.save_file_dir

OSS_ENDPOINT = appSettings.oss_endpoint
OSS_REGION = appSettings.oss_region
OSS_BUCKET_NAME = appSettings.oss_bucket_name


router = APIRouter(
    prefix="/api/file",
    tags=["api_file"],
)


@router.post('/upload')
async def memoir_upload_file(
    id: int = Body(None, description="回忆录ID"),
    type: int = Body(default=0, description="回忆录ID"),  # 文件类型
    file_id: Optional[int] = None,  # 文件ID
    file: UploadFile = File(...),
    *,
    request: Request,
) -> HttpResponse:
    """
    上传文件

    Args:
        request (Request): 请求
        id (Optional[int], optional): 文件ID. Defaults to None.
        file (UploadFile, optional): 文件. Defaults to File(...).

    Returns:
        HttpResponse: 响应
    """
    request_id: str = request.state.request_id

    product_id = id

    body_file_name = file.filename

    file_name, file_ext = os.path.splitext(body_file_name)
    file_content_type = file.content_type

    timestamp_ms = int(time.time() * 1000)
    file_uuid = get_uuid()
    save_name = f'memoir_{timestamp_ms}_{file_uuid}{file_ext}'

    if APP_ENV == 'local':
        remote_save_status = await save_remote_file(file, save_name)
        if not remote_save_status:
            return ResponseFail('远程保存文件失败')
    else:
        save_status = await save_local_file(file, save_name)
        if not save_status:
            return ResponseFail('本地保存文件失败')

    return ResponseSuccess('success')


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
def get_file_stream(file_path: str, request: Request) -> Union[FileResponse, HttpResponse]:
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
