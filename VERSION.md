<!--
 * @Author: matiastang
 * @Date: 2024-07-23 17:28:25
 * @LastEditors: matiastang
 * @LastEditTime: 2025-08-21 17:37:27
 * @FilePath: /webforge/VERSION.md
 * @Description: 版本说明
-->
# 版本更新说明

## 更新列表

### v0.0.12 - 2025-09-05

#### Docker容器化修复
- 🐛 **修复Playwright浏览器安装问题**
  - 解决Docker镜像构建时Playwright浏览器未正确安装的问题
  - 修正Dockerfile中playwright install命令的执行时机
  - 确保浏览器在运行时阶段正确可用

- 🔧 **优化Docker构建流程**
  - 分离构建阶段和运行阶段的Playwright安装步骤
  - 解决容器启动时"Executable doesn't exist"错误
  - 完善/api/convert/url接口的正常运行

- 📝 **版本信息更新**
  - 统一更新所有配置文件中的版本号
  - 保持版本信息一致性

### v0.0.11 - 2025-09-05

#### Docker镜像大小优化
- 🔧 **多阶段构建优化**
  - 采用多阶段构建分离构建依赖和运行环境
  - Build stage: 仅包含编译时依赖（build-essential等）
  - Runtime stage: 仅包含运行时必需组件
  - 减少最终镜像中的不必要文件和依赖

- 📦 **依赖管理优化**
  - 使用 `--no-install-recommends` 避免安装推荐包
  - 移除重复的系统包（如libasound2）
  - 优化包管理器清理：`autoremove`, `autoclean`
  - 清理所有缓存目录：pip缓存、临时文件、apt缓存

- 📁 **文件排除优化**
  - 扩展 `.dockerignore` 排除更多开发文件
  - 排除编辑器备份文件、CI配置、开发脚本
  - 排除大型压缩文件和临时文件
  - 预期从1.8GB减少到约800MB-1GB

#### 虚拟环境隔离
- 🐍 **Python环境优化**
  - 使用虚拟环境隔离Python依赖
  - 构建阶段安装依赖，运行阶段复用环境
  - 避免全局Python环境污染
  - 提升依赖管理的可靠性

---

### v0.0.10 - 2025-09-05

#### Playwright依赖修复
- 🎭 **完善Playwright浏览器依赖**
  - 添加缺失的系统依赖包：`libnspr4`, `libnss3`, `libxdamage1`, `libxrandr2`
  - 新增GUI相关依赖：`libpangocairo-1.0-0`, `libatk1.0-0`, `libcairo-gobject2`, `libgtk-3-0`, `libgdk-pixbuf2.0-0`
  - 使用 `playwright install-deps chromium` 自动安装Chromium运行所需的所有依赖
  - 修复容器中调用 `/api/convert/url` 接口时的"Host system is missing dependencies"错误

#### Docker镜像优化
- 🐳 **系统依赖完善**
  - 确保Playwright在容器环境中可正常启动浏览器
  - 优化依赖安装顺序，先安装基础依赖再安装Playwright特定依赖
  - 保持镜像大小优化，清理不必要的apt缓存文件
  - 提升Web页面转换功能的稳定性和可靠性

---

### v0.0.9 - 2025-09-05

#### Docker时区和网络配置优化
- 🕒 **动态时区配置**
  - 使用 volume 挂载方式实现时区自动同步：`/etc/localtime:/etc/localtime:ro`
  - 支持宿主机时区自动同步，无需手动配置固定时区
  - 容器时区与宿主机保持一致，适配任何地区的服务器部署
  - 移除硬编码的 `TZ=Asia/Shanghai` 环境变量配置

#### Docker网络访问修复
- 🌐 **容器网络配置优化**
  - 修复容器内应用绑定 `127.0.0.1` 导致宿主机无法访问的问题
  - 将 `.env.local` 中 `APP_HOST` 从 `127.0.0.1` 改为 `0.0.0.0`
  - 确保容器内服务可通过 `http://localhost:8000` 正常访问
  - 统一所有环境的网络配置，提升开发和部署的一致性

#### 配置灵活性提升
- ⚙️ **跨环境兼容性**
  - 时区配置自适应不同的服务器环境（亚洲、欧洲、美洲等）
  - 网络配置支持容器化部署的标准实践
  - 保持配置文件的简洁性，移除环境特定的硬编码值
  - 提升 Docker 配置的可移植性和维护性

#### 验证结果
- ✅ **时区同步验证**
  - 容器时间: `Fri Sep 5 15:43:01 CST 2025`
  - 宿主机时间: `2025年 9月 5日 星期五 15时43分07秒 CST`
  - 应用日志时间: `2025-09-05 15:42:55.486` (CST时区)

- ✅ **网络访问验证**
  - 应用绑定: `http://0.0.0.0:8000` (容器内全地址监听)
  - 外部访问: `http://localhost:8000` (宿主机访问正常)
  - 健康检查: 容器间通信和宿主机访问均正常

---

### v0.0.8 - 2025-09-05

#### Docker容器化支持
- 🐳 **完整的Docker配置**
  - 新增 `Dockerfile` 基于 Python 3.11-slim 构建
  - 包含 Playwright 浏览器和系统依赖安装
  - 设置健康检查和生产环境优化配置
  - 支持容器内文件存储和日志管理

#### Docker Compose 多环境支持
- 🎯 **三种运行模式**
  - **webforge**: 基础开发环境，包含完整环境变量配置
  - **webforge-local**: 本地测试环境，使用 `.env.local` 配置文件
  - **webforge-prod**: 生产环境，使用 `.env.prod` 配置文件
  - 支持环境变量覆盖和敏感信息管理

#### 完整的环境变量配置
- ⚙️ **统一配置管理**
  - 服务配置: `APP_ENV`, `APP_NAME`, `APP_VERSION`, `APP_DEBUG`, `APP_RELOAD`
  - 文件存储: `SAVE_FILE_DIR` 容器路径配置
  - OSS配置: 完整的阿里云OSS连接参数
  - MinIO配置: 完整的MinIO对象存储参数
  - 生产环境安全优化 (`APP_DEBUG=false`, `APP_RELOAD=false`)

#### 容器化安全和性能优化
- 🔒 **安全配置**
  - `.dockerignore` 文件排除敏感信息和不必要文件
  - 环境变量分离，避免在compose文件中暴露密钥
  - 容器健康检查和自动重启配置
  - 使用 Docker volumes 替代 bind mounts，避免 macOS 文件共享权限问题
  - 独立的持久化存储卷，确保数据安全和容器间隔离

#### 端口配置优化
- 🔧 **统一端口配置**
  - 统一所有环境使用8000端口，简化部署和管理
  - 修正 docker-compose.yml 中的端口映射与配置文件保持一致
  - 避免重新构建镜像，提高部署效率
  - 解决 macOS Docker 文件共享权限问题，使用 Docker volumes

#### Docker 使用示例

**基础开发环境:**
```bash
docker compose up webforge
```

**本地测试环境:**
```bash
docker compose --profile local up webforge-local
```

**生产环境:**
```bash
docker compose --profile prod up webforge-prod
```

**构建和运行:**
```bash
# 构建镜像
docker build -t webforge .

# 后台运行
docker compose up -d webforge

# 查看日志
docker compose logs -f webforge
```

**访问地址:**
- 所有环境统一访问: http://localhost:8000

---

### v0.0.7 - 2025-09-04

#### 文件上传功能重构
- 🚀 **完全重构文件上传接口**
  - 重新设计 `/api/file/upload` 接口，参考 `/api/convert/url` 的设计模式
  - 移除 `file_prefix` 参数，新增 `storagePath` 参数支持自定义存储路径
  - 使用 `StorageType` 枚举类型替代字符串参数，提高类型安全性
  - 统一三种存储类型的处理逻辑和错误处理

#### 响应格式简化
- 📋 **简化API响应**
  - **本地存储**: 只返回 `{"url": "/api/file/stream/..."}`
  - **OSS/MinIO**: 返回 `{"url": "预签名URL", "expires_at": 时间戳}`
  - 移除冗余的文件信息字段，只保留必要的访问信息
  - 统一12小时有效期的预签名URL生成

#### 存储路径管理
- 🗂️ **灵活的路径管理**
  - 支持 `storagePath` 参数指定自定义存储路径
  - 自动处理路径格式，支持多层目录结构
  - 未指定路径时默认存储在根目录，保持向下兼容
  - 统一本地、OSS、MinIO的路径处理逻辑

#### 技术改进
- 🔧 **代码质量提升**
  - 使用 `random_file_name()` 生成唯一文件名
  - 完善的异常处理和错误日志记录
  - 移除未使用的导入和变量，通过代码检查
  - 统一导入排序和代码格式化

#### API 使用示例

**本地存储 (指定路径):**
```bash
curl -X POST "http://localhost:8000/api/file/upload" \
  -F "storageType=local" \
  -F "storagePath=uploads/documents" \
  -F "file=@your-file.pdf"
```

**OSS存储:**
```bash
curl -X POST "http://localhost:8000/api/file/upload" \
  -F "storageType=oss" \
  -F "storagePath=user-files" \
  -F "file=@your-image.jpg"
```

**MinIO存储 (根目录):**
```bash
curl -X POST "http://localhost:8000/api/file/upload" \
  -F "storageType=minio" \
  -F "file=@your-data.json"
```

#### 响应示例

**本地存储响应:**
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "url": "/api/file/stream/uploads/documents/filename-timestamp.pdf"
  }
}
```

**OSS/MinIO响应:**
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "url": "https://presigned-url-with-12h-expiry...",
    "expires_at": 1757061928
  }
}
```

---

### v0.0.6 - 2025-09-04

#### 新增功能
- 🗂️ **本地存储路径支持**
  - 本地存储现在支持 `storagePath` 参数，可创建子目录结构
  - 支持多层目录如 `reports/2024/q3`，自动创建父目录
  - 与 OSS/MinIO 保持一致的路径处理逻辑
  - 无路径指定时文件保存在根目录，保持向下兼容

#### 路由修复
- 🔧 **文件API路由注册**
  - 修复了 `/api/file/*` 路由"接口不存在"的问题
  - 在路由注册中添加了 `file_api` 导入和注册
  - 现在所有文件相关API都可以正常访问

#### URL处理优化
- 🌐 **中文文件名支持**
  - 文件流API现在支持包含中文字符的文件路径
  - 添加了 `urllib.parse.unquote()` 处理URL编码
  - 修复了路径中特殊字符导致的访问问题
  - 详细的路径解码日志记录

#### API一致性改进
- 📋 **统一响应格式**
  - 文件流API错误情况现在使用 `ResponseFail` 替代 `HTTPException`
  - 保持所有API错误响应格式的一致性
  - 使用 `Union[FileResponse, HttpResponse]` 返回类型
  - 提升前端错误处理的统一性

#### 依赖管理
- 📦 **添加必需依赖**
  - 添加 `python-multipart==0.0.9` 支持文件上传功能
  - 更新 `requirements.txt` 确保所有文件处理功能正常工作

#### 接口功能完善
- 🔄 **删除和访问接口增强**
  - 文件删除API支持子目录路径：`POST /api/file/delete`
  - 文件流API支持子目录访问：`GET /api/file/stream/{file_path:path}`
  - 统一的安全检查防止路径遍历攻击
  - 完整的错误处理和日志记录

#### API 使用示例

**本地存储带路径:**
```json
{
  "url": "https://example.com",
  "fileType": "pdf",
  "storageType": "local",
  "storagePath": "reports/2024/q3"
}
```

**访问子目录文件:**
```
GET /api/file/stream/reports/2024/q3/report-2025-09-04.pdf
```

**删除子目录文件:**
```json
{
  "file_path": "reports/2024/q3/report-2025-09-04.pdf"
}
```

---

### v0.0.5 - 2025-09-04

#### API接口优化
- 🔧 **优化接口返回信息**
  - 简化返回数据结构，只返回必要的字段信息
  - 本地存储只返回 `url` 字段
  - OSS/MinIO存储返回 `url`、`size`、`expires_at` 三个字段
  - 使用Unix时间戳表示过期时间，便于客户端判断

#### 错误处理增强
- ⚠️ **完善错误处理机制**
  - 文件保存失败时返回HTTP 500错误和具体失败原因
  - 预签名URL生成失败时返回明确错误提示
  - 统一错误响应格式，提供详细的错误信息

#### 技术改进
- 🛡️ **代码质量提升**
  - 修复代码中未使用变量的警告
  - 优化代码结构和错误处理逻辑
  - 修复本地文件流接口的路径配置问题

#### API 返回格式示例

**本地存储成功响应:**
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "url": "/api/file/stream/filename.pdf"
  }
}
```

**OSS/MinIO存储成功响应:**
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "url": "https://presigned-url-with-12h-expiry...",
    "size": 12345,
    "expires_at": 1757017928
  }
}
```

**错误响应:**
```json
{
  "code": 500,
  "message": "具体错误信息",
  "data": null
}
```

---

### v0.0.4 - 2025-09-04

#### 新增功能
- 🗂️ **自定义存储路径支持**
  - 新增 `storagePath` 可选参数，允许用户指定文件存储路径
  - 支持多层目录结构，如 `documents/reports/2024/q3`
  - 未指定路径时默认存储在 bucket 根目录，保持向下兼容
  - 同时支持 OSS 和 MinIO 的自定义路径存储

#### 开发体验优化
- 🔧 **更新 VS Code 调试配置**
  - 调试时自动使用 `.env.local` 环境配置文件
  - 简化本地开发环境配置流程

#### 技术改进
- 🛡️ **增强路径处理逻辑**
  - 自动处理路径中的斜杠，确保路径格式正确
  - 统一 PDF 和 DOCX 文件的存储路径处理

#### API 使用示例

**自定义路径存储:**
```json
{
  "url": "https://example.com",
  "fileType": "pdf",
  "viewport": "landscape",
  "name": "quarterly_report",
  "storageType": "oss",
  "storagePath": "reports/2024/q3"
}
```

**根目录存储（兼容旧版本）:**
```json
{
  "url": "https://example.com",
  "fileType": "docx",
  "storageType": "minio"
}
```

---

### v0.0.3

完善了阿里云OSS存储功能，实现了与MinIO一致的存储接口。以下是实现的功能总结：

✅ 已完成的功能

1. 完善OSS工具类 (app/utils/oss_util.py)

- 改进认证处理：优雅处理环境变量未配置的情况
- 新增save_oss_file()函数：与MinIO功能保持一致，支持多种文件类型上传
- 完善预签名URL生成：支持自定义过期时间，默认1小时
- 新增文件删除功能：delete_oss_file()
- 新增连接检查功能：check_oss_connection()
- 统一错误处理：详细的错误日志和异常处理

2. 更新转换API (app/router/convert/url_convert.py)

- 在StorageType枚举中添加了OSS = "oss"选项
- PDF和DOCX转换都支持OSS存储选择
- 添加了OSS健康检查端点：/api/convert/health/oss
- 添加了综合存储健康检查：/api/convert/health/storage

3. 创建OSS测试 (tests/test_oss_connection.py)

- 独立的OSS连接测试脚本
- 支持基础OSS功能测试（连接、上传、下载、删除）
- 支持WebForge集成测试（异步文件上传）
- 详细的测试结果输出和错误诊断

4. 更新测试文档 (tests/README.md)

- 添加了OSS测试的详细说明
- 提供了完整的测试步骤和要求
- 包含所有健康检查API的说明

🚀 使用方法

API请求示例（OSS存储）：
{
  "url": "https://example.com",
  "fileType": "pdf",
  "viewport": "landscape", 
  "name": "示例文件",
  "storageType": "oss"
}

健康检查API：
- GET /api/convert/health/oss - 检查OSS连接状态
- GET /api/convert/health/storage - 检查所有存储服务状态

✨ 支持的存储类型

现在WebForge项目支持三种存储方式：
1. 本地存储 (local) - 默认，文件保存在save_files/目录
2. MinIO存储 (minio) - 文件保存到本地MinIO实例
3. 阿里云OSS存储 (oss) - 文件保存到阿里云对象存储服务，自动生成24小时有效的预签名URL

所有存储类型都支持PDF和DOCX格式，具有一致的API接口和错误处理。

🔒 安全性改进

- 隐藏了所有OSS真实配置信息，防止敏感信息泄露
- 使用环境变量管理敏感配置，提高安全性

### v0.0.2

添加了MinIO存储功能。以下是实现的功能总结：

✅ 已完成的功能

1. MinIO依赖和配置

- 在requirements.txt中添加了minio==7.2.9依赖
- 在app/config/app_config.py中添加了MinIO配置参数：
  - minio_endpoint: str = "127.0.0.1:9000"
  - minio_access_key: str = "root"
  - minio_secret_key: str = "密码"
  - minio_bucket_name: str = "default"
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
    "bucket_name": "default",
    "url": "http://127.0.0.1:9000/default/pdf/示例文件-2025-08-21-16-30-00.pdf",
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