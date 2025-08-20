'''
Author: matiastang
Date: 2024-05-30 15:21:56
LastEditors: matiastang
LastEditTime: 2025-08-20 16:58:12
FilePath: /webforge/app/utils/time_util.py
Description: time
'''
import time
from datetime import datetime


def get_current_timestamp():
    """获取当前时间戳"""
    return time.time()


def get_timestamp_s():
    """获取当前时间戳（秒）"""
    return int(time.time())


def get_timestamp_ms():
    """获取当前时间戳（毫秒）"""
    return int(time.time() * 1000)


def get_current_time_isoformat():
    """获取ISO 8601格式的当前时间字符串"""
    return datetime.now().isoformat()
