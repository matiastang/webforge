# -*- coding: utf-8 -*-
import os
from itertools import islice

import oss2
from loguru import logger
from oss2.credentials import EnvironmentVariableCredentialsProvider

# import random
from app.config import appSettings

OSS_ENDPOINT = appSettings.oss_endpoint
OSS_REGION = appSettings.oss_region
OSS_BUCKET_NAME = appSettings.oss_bucket_name

# 检查环境变量是否已设置
required_env_vars = ['OSS_ACCESS_KEY_ID', 'OSS_ACCESS_KEY_SECRET']
for var in required_env_vars:
    if var not in os.environ:
        logger.error(f"Environment variable {var} is not set.")
        exit(1)

# 从环境变量中获取访问凭证
auth = oss2.ProviderAuthV4(EnvironmentVariableCredentialsProvider())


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
        logger.info(f"File uploaded successfully, status code: {result.status}")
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


def get_object_url(name: str) -> str:
    """
    获取文件临时地址

    Args:
        name (str): 文件名称

    Returns:
        str: 临时地址
    """

    bucket = oss2.Bucket(auth, OSS_ENDPOINT, OSS_BUCKET_NAME, region=OSS_REGION)

    # 填写Object完整路径，例如exampledir/exampleobject.txt。Object完整路径中不能包含Bucket名称。
    object_name = f'test/{name}'

    # 生成下载文件的预签名URL，有效时间为600秒。
    # 生成预签名URL时，OSS默认会对Object完整路径中的正斜线（/）进行转义，从而导致生成的签名URL无法直接使用。
    # 设置slash_safe为True，OSS不会对Object完整路径中的正斜线（/）进行转义，此时生成的签名URL可以直接使用。
    url: str = bucket.sign_url('GET', object_name, 600, slash_safe=True)
    print('预签名URL的地址为：', url)
    return url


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
