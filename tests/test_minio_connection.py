#!/usr/bin/env python3
"""
测试MinIO连接的独立脚本
"""
from minio import Minio
from minio.error import S3Error

# MinIO配置
MINIO_ENDPOINT = "127.0.0.1:9000"
MINIO_ACCESS_KEY = "minioadmin"
MINIO_SECRET_KEY = "minioadmin"
MINIO_BUCKET_NAME = "default"
MINIO_SECURE = False


def test_minio_connection():
    """测试MinIO连接"""
    try:
        # 创建MinIO客户端
        client = Minio(
            MINIO_ENDPOINT,
            access_key=MINIO_ACCESS_KEY,
            secret_key=MINIO_SECRET_KEY,
            secure=MINIO_SECURE
        )

        print(f"正在连接MinIO: {MINIO_ENDPOINT}")

        # 测试连接 - 列出所有存储桶
        buckets = list(client.list_buckets())
        print(f"✅ MinIO连接成功！发现 {len(buckets)} 个存储桶:")

        for bucket in buckets:
            print(f"  - {bucket.name} (创建时间: {bucket.creation_date})")

        # 检查目标存储桶是否存在
        if client.bucket_exists(MINIO_BUCKET_NAME):
            print(f"✅ 目标存储桶 '{MINIO_BUCKET_NAME}' 已存在")
        else:
            print(f"⚠️  目标存储桶 '{MINIO_BUCKET_NAME}' 不存在，尝试创建...")
            try:
                client.make_bucket(MINIO_BUCKET_NAME)
                print(f"✅ 成功创建存储桶 '{MINIO_BUCKET_NAME}'")
            except S3Error as e:
                print(f"❌ 创建存储桶失败: {e}")
                return False

        # 测试上传一个小文件
        test_content = b"Hello MinIO! This is a test file."
        test_object_name = "test/hello.txt"

        try:
            import io
            data_stream = io.BytesIO(test_content)
            client.put_object(
                bucket_name=MINIO_BUCKET_NAME,
                object_name=test_object_name,
                data=data_stream,
                length=len(test_content),
                content_type="text/plain"
            )
            print(f"✅ 测试文件上传成功: {test_object_name}")

            # 生成访问URL
            file_url = f"http://{MINIO_ENDPOINT}/{MINIO_BUCKET_NAME}/{test_object_name}"
            print(f"📁 文件访问URL: {file_url}")

            # 清理测试文件
            client.remove_object(MINIO_BUCKET_NAME, test_object_name)
            print("🗑️  测试文件已清理")

        except S3Error as e:
            print(f"❌ 文件上传测试失败: {e}")
            return False

        return True

    except Exception as e:
        print(f"❌ MinIO连接失败: {e}")
        return False


if __name__ == "__main__":
    print("=" * 50)
    print("MinIO连接测试")
    print("=" * 50)

    success = test_minio_connection()

    print("=" * 50)
    if success:
        print("🎉 所有测试通过！MinIO配置正确。")
    else:
        print("💔 测试失败，请检查MinIO配置。")
    print("=" * 50)
