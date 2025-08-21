<!--
 * @Author: matiastang
 * @Date: 2024-07-23 17:28:25
 * @LastEditors: matiastang
 * @LastEditTime: 2025-08-21 17:07:24
 * @FilePath: /webforge/VERSION.md
 * @Description: 版本说明
-->
# 版本更新说明

## 更新列表

### v0.0.2

添加了MinIO存储功能。以下是实现的功能总结：

✅ 已完成的功能

1. MinIO依赖和配置

- 在requirements.txt中添加了minio==7.2.9依赖
- 在app/config/app_config.py中添加了MinIO配置参数：
  - minio_endpoint: str = "127.0.0.1:9000"
  - minio_access_key: str = "root"
  - minio_secret_key: str = "18380449615"
  - minio_bucket_name: str = "matiaspress"
  - minio_secure: bool = False

2. MinIO工具类

创建了app/utils/minio_util.py，包含：
- MinIOClient单例类：管理MinIO客户端连接
- save_minio_file()函数：支持多种文件类型上传（UploadFile、bytes、文件路径、BytesIO）
- 辅助函数：连接检查、预签名URL生成、文件删除、文件列表等

3. API更新

更新了app/router/convert/url_convert.py：
- 添加了StorageType枚举（LOCAL、MINIO）
- 在ConvertBody中增加了storageType参数
- PDF和DOCX转换都支持选择存储方式
- 添加了/api/convert/health/minio健康检查端点

4. 测试文件组织

- 创建了tests/目录
- 移动了test_minio_connection.py到测试目录
- 添加了测试说明文档

🚀 使用方法

API请求示例

{
  "url": "https://example.com",
  "fileType": "pdf",
  "viewport": "landscape",
  "name": "示例文件",
  "storageType": "minio"
}

响应格式（MinIO存储）

{
  "code": 200,
  "message": "success",
  "data": {
    "success": true,
    "message": "文件上传成功",
    "object_name": "pdf/示例文件-2025-08-21-16-30-00.pdf",
    "bucket_name": "matiaspress",
    "url": "http://127.0.0.1:9000/matiaspress/pdf/示例文件-2025-08-21-16-30-00.pdf",
    "size": 12345,
    "content_type": "application/pdf",
    "etag": "..."
  }
}

健康检查

curl http://localhost:8080/api/convert/health/minio

运行测试

source venv/bin/activate
python tests/test_minio_connection.py

现在你的WebForge项目支持两种存储方式：
- 本地存储（默认）：文件保存在save_files/目录
- MinIO存储：文件保存在MinIO对象存储中，自动生成访问URL

所有功能都已测试并正常工作！

### v0.0.1

* 添加通过url生成网页的PDF和Word功能
* 项目搭建