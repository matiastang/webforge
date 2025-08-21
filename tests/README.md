# 测试文件夹

本文件夹包含WebForge项目的各种测试文件。

## 测试文件说明

- `test_minio_connection.py` - MinIO对象存储连接测试
- `test_oss_connection.py` - 阿里云OSS对象存储连接测试

## 运行测试

### MinIO连接测试
```bash
# 激活虚拟环境
source venv/bin/activate

# 运行MinIO连接测试
python tests/test_minio_connection.py
```

#### MinIO测试要求
- 确保MinIO服务在Docker中运行（http://127.0.0.1:9000）
- 确保存储桶存在
- 确保有正确的访问凭据

### OSS连接测试
```bash
# 设置OSS环境变量
export OSS_ACCESS_KEY_ID=your_access_key_id
export OSS_ACCESS_KEY_SECRET=your_access_key_secret

# 激活虚拟环境
source venv/bin/activate

# 运行OSS连接测试
python tests/test_oss_connection.py
```

#### OSS测试要求
- 确保设置了正确的OSS_ACCESS_KEY_ID环境变量
- 确保设置了正确的OSS_ACCESS_KEY_SECRET环境变量
- 确保存储桶存在且有权限访问
- 确保网络可以访问OSS服务端点

## 存储服务健康检查API

项目提供了以下健康检查端点：

- `GET /api/convert/health/minio` - 检查MinIO连接状态
- `GET /api/convert/health/oss` - 检查OSS连接状态  
- `GET /api/convert/health/storage` - 检查所有存储服务状态

## 支持的存储类型

1. **本地存储 (local)** - 默认，文件保存在 `save_files/` 目录
2. **MinIO存储 (minio)** - 文件保存到本地MinIO实例
3. **阿里云OSS存储 (oss)** - 文件保存到阿里云对象存储服务