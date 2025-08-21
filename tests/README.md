# 测试文件夹

本文件夹包含WebForge项目的各种测试文件。

## 测试文件说明

- `test_minio_connection.py` - MinIO连接测试
- 其他测试文件将在此添加...

## 运行测试

### MinIO连接测试
```bash
# 激活虚拟环境
source venv/bin/activate

# 运行MinIO连接测试
python tests/test_minio_connection.py
```

## 测试要求

- 确保MinIO服务在Docker中运行（http://127.0.0.1:9000）
- 确保存储桶"matiaspress"存在
- 确保有正确的访问凭据（root/18380449615）