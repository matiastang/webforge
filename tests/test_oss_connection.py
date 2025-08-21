#!/usr/bin/env python3
"""
测试阿里云OSS连接的独立脚本
"""
import os
from itertools import islice

import oss2
from oss2.credentials import EnvironmentVariableCredentialsProvider

# OSS配置 - 从环境变量读取
OSS_ENDPOINT = "https://oss-region.aliyuncs.com"
OSS_BUCKET_NAME = "your-bucket-name"
OSS_REGION = "your-region"


def test_oss_connection():
    """测试OSS连接"""
    try:
        # 检查环境变量
        required_env_vars = ['OSS_ACCESS_KEY_ID', 'OSS_ACCESS_KEY_SECRET']
        missing_vars = [var for var in required_env_vars if var not in os.environ]

        if missing_vars:
            print(f"❌ 缺少环境变量: {', '.join(missing_vars)}")
            print("请设置以下环境变量：")
            for var in missing_vars:
                print(f"  export {var}=your_value")
            return False

        print(f"正在连接OSS: {OSS_ENDPOINT}")
        print(f"存储桶: {OSS_BUCKET_NAME}")

        # 创建认证
        auth = oss2.ProviderAuthV4(EnvironmentVariableCredentialsProvider())
        bucket = oss2.Bucket(auth, OSS_ENDPOINT, OSS_BUCKET_NAME, region=OSS_REGION)

        # 测试连接 - 列出前5个对象
        try:
            objects = list(islice(oss2.ObjectIterator(bucket), 5))
            print("✅ OSS连接成功！存储桶中有文件")

            if objects:
                print(f"发现 {len(objects)} 个文件（显示前5个）:")
                for obj in objects:
                    print(f"  - {obj.key} (大小: {obj.size} 字节, 修改时间: {obj.last_modified})")
            else:
                print("存储桶为空")

        except oss2.exceptions.OssError as e:
            if e.code == 'NoSuchBucket':
                print(f"❌ 存储桶 '{OSS_BUCKET_NAME}' 不存在")
                return False
            else:
                print(f"❌ 列出对象失败: {e}")
                return False

        # 测试上传一个小文件
        test_content = b"Hello OSS! This is a test file from WebForge."
        test_object_name = "test/webforge_hello.txt"

        try:
            # 上传测试文件
            result = bucket.put_object(test_object_name, test_content)
            print(f"✅ 测试文件上传成功: {test_object_name}")
            print(f"   状态码: {result.status}")
            print(f"   ETag: {result.etag}")

            # 生成预签名URL
            url = bucket.sign_url('GET', test_object_name, 3600, slash_safe=True)
            print(f"📁 文件访问URL (1小时有效): {url}")

            # 测试下载
            download_result = bucket.get_object(test_object_name)
            downloaded_content = download_result.read()

            if downloaded_content == test_content:
                print("✅ 文件下载验证成功")
            else:
                print("❌ 文件内容验证失败")
                return False

            # 清理测试文件
            bucket.delete_object(test_object_name)
            print("🗑️  测试文件已清理")

        except oss2.exceptions.OssError as e:
            print(f"❌ 文件操作测试失败: {e}")
            return False

        return True

    except oss2.exceptions.OssError as e:
        print(f"❌ OSS连接失败: {e}")
        return False
    except Exception as e:
        print(f"❌ 未知错误: {e}")
        return False


async def test_oss_with_webforge_config():
    """使用WebForge项目配置测试OSS"""
    try:
        # 尝试导入项目配置
        import sys
        sys.path.append('/Volumes/MatiasData/MatiasTang/MTGitHub/OpenProjects/webforge')

        from app.utils.oss_util import check_oss_connection, save_oss_file

        print("\n" + "=" * 50)
        print("使用WebForge配置测试OSS")
        print("=" * 50)

        # 测试连接
        if check_oss_connection():
            print("✅ WebForge OSS配置连接正常")

            # 测试文件上传
            test_content = b"WebForge OSS integration test file."
            test_result = await save_oss_file(
                test_content,
                "test/webforge_integration_test.txt",
                content_type="text/plain"
            )

            if test_result["success"]:
                print("✅ WebForge OSS文件上传测试成功")
                print(f"   文件URL: {test_result['url']}")
                print(f"   文件大小: {test_result['size']} 字节")
                print(f"   ETag: {test_result['etag']}")
            else:
                print(f"❌ WebForge OSS文件上传测试失败: {test_result['message']}")

        else:
            print("❌ WebForge OSS配置连接失败")

    except ImportError:
        print("⚠️  无法导入WebForge配置，跳过WebForge配置测试")
    except Exception as e:
        print(f"❌ WebForge配置测试失败: {e}")


async def main():
    """主函数"""
    print("=" * 50)
    print("阿里云OSS连接测试")
    print("=" * 50)

    success = test_oss_connection()

    print("=" * 50)
    if success:
        print("🎉 基础OSS测试通过！")

        # 测试WebForge集成
        await test_oss_with_webforge_config()

    else:
        print("💔 OSS测试失败，请检查配置。")
        print("\n配置检查清单:")
        print("1. 确保设置了OSS_ACCESS_KEY_ID环境变量")
        print("2. 确保设置了OSS_ACCESS_KEY_SECRET环境变量")
        print("3. 确保存储桶名称正确")
        print("4. 确保网络连接正常")
    print("=" * 50)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
