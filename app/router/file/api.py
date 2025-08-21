'''
Author: matiastang
Date: 2024-10-18 15:23:21
LastEditors: matiastang
LastEditTime: 2025-08-21 14:13:20
FilePath: /webforge/app/router/file/api.py
Description: 文件
'''
import os
import time
from typing import Optional

from fastapi import APIRouter, Body, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from loguru import logger
from pydantic import BaseModel, Field

from app.config import appSettings
from app.types.response.http_response import HttpResponse, ResponseFail, ResponseSuccess
from app.utils.file_util import save_local_file, save_remote_file
from app.utils.uuid_util import get_uuid

APP_ENV = appSettings.app_env


UPLOAD_FILE_DIR = appSettings.upload_file_dir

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

    id: int = Field(description='文件ID')


@router.post('/delete')
async def delete_file(body: DeleteFileBody, *, request: Request) -> HttpResponse:
    """
    删除文件

    Args:
        body (DeleteFileBody): 请求体
        request (Request): 请求

    Returns:
        HttpResponse: 响应
    """
    request_id: str = request.state.request_id

    # user_info: UserInfo | None = request.state.user_info
    # if not isinstance(user_info, UserInfo):
    #     return ResponseFail('用户登录信息异常', code=401)
    # user_id = user_info.id

    # file_id = body.id

    # sql = "UPDATE memoir_audio SET disabled=%s WHERE id=%s AND user_id=%s;"
    # res = execute(sql, (1, user_id, file_id))
    # if res is None:
    #     logger.error(f"{request_id}：用户{user_id}删除文件ID={file_id}失败")
    #     return ResponseFail("文件删除失败", code=500)
    return ResponseSuccess(True)


@router.get("/stream/{file_name}")
def get_file_stream(file_name: str, request: Request) -> FileResponse:
    """
    获取文件流

    Args:
        file_name (str): 文件名称
        request (Request): 请求信息

    Raises:
        HTTPException: 请求失败

    Returns:
        FileResponse: 文件响应
    """

    request_id: str = request.state.request_id

    file_path = os.path.join(UPLOAD_FILE_DIR, file_name)

    if not os.path.exists(file_path):
        logger.error(f"{request_id}：文件{file_name}不存在")
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(path=file_path, filename=file_name, media_type='application/octet-stream')
