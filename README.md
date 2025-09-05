<!--
 * @Author: matiastang
 * @Date: 2024-09-27 14:53:02
 * @LastEditors: matiastang
 * @LastEditTime: 2025-08-21 18:00:00
 * @FilePath: /webforge/README.md
 * @Description: WebForge README
-->
# WebForge

## 简介

`WebForge`是基于`Python`的`FastAPI`框架开发的网页工具项目。实现了：

* 网页转Word文档 (DOCX)
* 网页转PDF文件
* 多种存储方式：本地存储、MinIO对象存储、阿里云OSS存储

## 功能特性

- **网页转换**：支持将任意网页URL转换为PDF或Word文档
- **多存储支持**：支持本地、MinIO、阿里云OSS三种存储方式
- **健康检查**：提供存储服务健康状态监控API
- **自定义视图**：支持多种视窗尺寸（横屏、竖屏、移动端等）
- **异步处理**：基于FastAPI异步框架，高性能处理
- **安全配置**：环境变量管理敏感配置，避免凭据泄露

## 环境

* `python 3.12.3`

## 安装依赖

### 推荐：使用虚拟环境

建议创建虚拟环境导入依赖，避免依赖冲突。

```sh
# 创建虚拟环境
$ python3 -m venv venv

# 激活虚拟环境
$ source venv/bin/activate  # Linux/macOS
$ venv\Scripts\activate     # Windows

# 安装依赖
$ pip3 install -r requirements.txt
```

### 浏览器内核安装

安装Playwright浏览器内核：
```sh
$ playwright install chromium
```

### 生成依赖文件

```sh
$ pip3 freeze > requirements.txt
```

## 启动

项目有三种启动方式：

* 使用`python`直接启动
* 通过`uvicorn`启动
* 使用`gunicorn`启动

### 确认端口

部署时确认端口是否被占用
```sh
$ lsof -i:8000
```

如果别占用，则会显示占用该端口的进程的详细信息。

### `python`启动

* 默认环境(使用`.env`配置文件启动)
```sh
$ python3 main.py
```

* 生产环境(使用`.env.prod`配置文件启动)
```sh
$ python3 main.py --env=prod
```

**注意** 直接启动，需要注意`main.py`文件的`Shebang`配置，查看当前`python`的路径，确保`main.py`文件第一行配置为对应路径。
```sh
$ which python3
```

### `uvicorn`启动

* 默认环境(使用`.env`配置文件启动)
```sh
$ uvicorn main:server --port 8000 --env-file .env --reload
$ uvicorn main:server --port 8000 --reload
$ uvicorn main:server --reload
```

* 生产环境(使用`.env.prod`配置文件启动)
```sh
$ uvicorn main:server --port 8000 --env-file .env.prod
```

**提示** `uvicorn`还可以配置其他参数，具体查看[`uvicorn`](http://www.uvicorn.org/settings/)文档。

### `gunicorn`启动

使用`gunicorn`可以优化请求并发性能。

#### 通过参数启动

```sh
$ gunicorn -w 4 -b 127.0.0.1:8000 -k uvicorn.workers.UvicornWorker main:server
```

- `-w 4`：指定工作进程的数量。通常，这个数字应该设置为可用`CPU`核心的`2-4`倍。调整这个数字可以优化应用的性能。
- `-b` `127.0.0.1:8000` 服务启动在本地的`8000`端口
- `-k` `uvicorn.workers.UvicornWorker`：指定使用`Uvicorn`的工作类。
- `main:server`：指定应用的模块和应用实例名称。

#### 通过配置文件启动

将参数放到配置文件`gunicorn_config.py`中，启动时指定配置文件启动

```sh
$ gunicorn -c gunicorn_config.py main:server
```

## 主要依赖说明

### 核心框架
* `fastapi==0.116.1` - 现代高性能Web API框架
* `uvicorn==0.35.0` - ASGI服务器，用于启动FastAPI应用
* `gunicorn==23.0.0` - 生产环境WSGI服务器，优化并发性能
* `pydantic==2.11.7` - 数据验证和序列化
* `pydantic-settings==2.10.1` - 配置管理

### 文档处理
* `playwright==1.54.0` - 浏览器自动化，用于网页截图和PDF生成
* `python-docx==1.2.0` - Word文档生成
* `beautifulsoup4==4.13.4` - HTML/XML解析库
* `reportlab==4.4.3` - PDF文档生成
* `pillow==11.3.0` - 图像处理库

### 存储服务
* `minio==7.2.9` - **[新增]** MinIO对象存储客户端
* `oss2==2.19.1` - 阿里云OSS对象存储客户端
* `aiofiles==24.1.0` - 异步文件操作

### 工具库
* `loguru==0.7.3` - 高级日志记录
* `python-dotenv==1.1.1` - 环境变量管理
* `requests==2.32.5` - HTTP请求库

### 开发工具
* `pre-commit==4.3.0` - Git提交钩子，确保代码质量
* `isort==6.0.1` - 自动排序import语句
* `flake8==7.1.2` - 代码规范检查
* `autopep8==2.3.2` - 自动代码格式化
* `hacking==7.0.0` - OpenStack风格指南
* `flake8-chart==0.1.5` - Flake8图表插件

### MinIO相关依赖（新增）
MinIO对象存储功能需要以下额外依赖：
* `minio==7.2.9` - MinIO Python客户端SDK
* `argon2-cffi==25.1.0` - 加密库（MinIO依赖）
* `cffi==1.17.1` - C语言外部函数接口（加密库依赖）

### 快速安装核心依赖

```sh
# 安装完整依赖（推荐）
pip3 install -r requirements.txt

# 或手动安装核心依赖
pip3 install fastapi uvicorn gunicorn playwright python-docx beautifulsoup4 minio oss2 loguru pydantic pydantic-settings aiofiles
```

### `pre-commit`

引入`pre-commit`实现`git hooks`的提交审核

编写好`.pre-commit-config.yaml`后，添加
```sh
$ pre-commit install
```

自动更新
```sh
$ pre-commit autoupdate
```

清除缓存的预提交文件
```sh
$ pre-commit clean
```

## 环境配置

### 基础配置

复制环境配置文件：
```sh
# 开发环境
cp .env.example .env

# 生产环境  
cp .env.prod.example .env.prod
```

### 存储配置

项目支持三种存储方式，需要根据需求配置相应的环境变量：

#### 1. 本地存储（默认）
```bash
SAVE_FILE_DIR=save_files
```

#### 2. MinIO存储
```bash
MINIO_ENDPOINT=127.0.0.1:9000
MINIO_ACCESS_KEY=your_access_key
MINIO_SECRET_KEY=your_secret_key
MINIO_BUCKET_NAME=your_bucket
MINIO_SECURE=false
```

#### 3. 阿里云OSS存储
```bash
OSS_ACCESS_KEY_ID=your_access_key_id
OSS_ACCESS_KEY_SECRET=your_access_key_secret
OSS_ENDPOINT=https://oss-region.aliyuncs.com
OSS_BUCKET_NAME=your_bucket_name
OSS_REGION=your_region
```

## API 使用

### 网页转换API

**端点**: `POST /api/convert/url`

**请求体**:
```json
{
  "url": "https://example.com",
  "fileType": "pdf",  // pdf 或 docx
  "viewport": "landscape",  // 视窗类型
  "name": "示例文件",  // 可选，自定义文件名
  "storageType": "local"  // local, minio, 或 oss
}
```

**支持的视窗类型**:
- `landscape` (1920x1080) - 横屏
- `portrait` (1080x1920) - 竖屏  
- `pc` (1366x768) - 桌面端
- `ipad` (834x1194) - iPad
- `iphone` (390x844) - iPhone

### 健康检查API

- `GET /api/convert/health/minio` - 检查MinIO连接状态
- `GET /api/convert/health/oss` - 检查OSS连接状态
- `GET /api/convert/health/storage` - 检查所有存储服务状态

### 响应格式

成功响应:
```json
{
  "code": 200,
  "message": "success", 
  "data": {
    "success": true,
    "message": "文件上传成功",
    "file_name": "example-2025-08-21-18-00-00.pdf",
    "url": "https://your-storage.com/path/to/file.pdf",
    "size": 12345,
    "storage_type": "oss"
  }
}
```

## 测试

### 运行连接测试

```sh
# 测试MinIO连接
python tests/test_minio_connection.py

# 测试OSS连接（需要先设置环境变量）
export OSS_ACCESS_KEY_ID=your_key
export OSS_ACCESS_KEY_SECRET=your_secret
python tests/test_oss_connection.py
```

详细测试说明请查看 [tests/README.md](tests/README.md)

## 版本历史

- **v0.0.12** - 修复Docker容器化Playwright浏览器安装问题
- **v0.0.11** - Docker镜像大小优化和多阶段构建
- **v0.0.3** - 完善OSS对象存储支持并增强安全性
- **v0.0.2** - 添加MinIO对象存储支持
- **v0.0.1** - 基础网页转换功能

详细版本更新请查看 [VERSION.md](VERSION.md)

## 参考文档

### 核心框架
- [FastAPI](https://fastapi.tiangolo.com) - 现代Python Web框架
- [Uvicorn](http://www.uvicorn.org/settings/) - ASGI服务器
- [Gunicorn](https://gunicorn.org/) - Python WSGI服务器
- [Pydantic](https://docs.pydantic.dev/) - 数据验证库

### 存储服务
- [MinIO Python SDK](https://min.io/docs/minio/linux/developers/python/minio-py.html) - MinIO对象存储
- [阿里云OSS Python SDK](https://help.aliyun.com/document_detail/32026.html) - 阿里云对象存储

### 文档处理
- [Playwright Python](https://playwright.dev/python/) - 浏览器自动化
- [python-docx](https://python-docx.readthedocs.io/) - Word文档处理
- [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/bs4/doc/) - HTML解析

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！