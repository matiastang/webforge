# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

WebForge is a FastAPI-based Python web service that provides web-to-document conversion tools:
- Web page to Word document conversion
- Web page to PDF conversion

The application uses Playwright for web scraping and document generation capabilities.

## Development Commands

### Environment Setup
- Install dependencies: `pip3 install -r requirements.txt`
- Install Playwright browsers: `playwright install chromium`
- Install pre-commit hooks: `pre-commit install`

### Running the Application

**Direct Python execution:**
- Development: `python3 main.py`
- Production: `python3 main.py --env=prod`

**Using uvicorn:**
- Development: `uvicorn main:server --port 8000 --reload`
- With environment file: `uvicorn main:server --port 8000 --env-file .env --reload`
- Production: `uvicorn main:server --port 8000 --env-file .env.prod`

**Using gunicorn (production):**
- With config file: `gunicorn -c gunicorn_config.py main:server`
- Direct parameters: `gunicorn -w 4 -b 127.0.0.1:8000 -k uvicorn.workers.UvicornWorker main:server`

### Code Quality
- Format code: `autopep8 --max-line-length=120 --diff <file>`
- Sort imports: `isort <file>`
- Lint code: `flake8 --max-line-length=120 <file>`
- Pre-commit checks: `pre-commit run --all-files`

### Port Management
- Check port usage: `lsof -i:8000`

## Architecture

### Core Structure
- **main.py**: Application entry point, server instance creation and router registration
- **app/server/**: FastAPI application setup with singleton pattern and lifespan management
- **app/config/**: Configuration management using Pydantic settings
- **app/router/**: API route definitions organized by feature
- **app/middleware/**: Custom middleware for request handling
- **app/errors/**: Custom error handling and HTTP exceptions
- **app/utils/**: Utility functions for file operations, time, UUID, and OSS integration

### Key Components
- **AppSingleton**: Ensures single FastAPI instance with lifecycle management
- **Configuration**: Environment-based settings loading (.env, .env.prod)
- **Logging**: Loguru-based logging with daily rotation and 7-day retention
- **Router Registration**: Centralized router management in app/router/__init__.py
- **File Storage**: Local save_files/ directory with OSS integration support

### Dependencies
- **Core**: FastAPI, uvicorn, gunicorn for web service
- **Document Processing**: python-docx, playwright, beautifulsoup4
- **Validation**: Pydantic, pydantic-settings
- **Storage**: aiofiles, oss2 (Alibaba Cloud OSS)
- **Development**: pre-commit, isort, flake8, autopep8

## Configuration

The application uses Pydantic settings with environment variable support:
- Development config: `.env`
- Production config: `.env.prod`
- Key settings: app_host, app_port, save_file_dir, OSS credentials

## Pre-commit Hooks

Configured with:
- isort: Import sorting
- autopep8: Code formatting (max-line-length=120)
- flake8: Linting (excludes agent/*.py)
- auto-requirements: Automatic requirements.txt generation

## Language Preference

**重要提醒**: 所有回答应使用中文，除非用户明确要求使用其他语言。这适用于：
- 代码注释和说明
- 提交消息（commit messages）
- 文档更新
- 一般交流和问题解答
- 技术术语可在适当时保持英文（如变量名、API端点等）

## Docker相关

### 容器化部署
- 本地开发: `docker compose --profile local up webforge-local`
- 生产部署: `docker compose --profile prod up webforge-prod`
- 构建镜像: `docker compose build`

### 版本管理
- 当前版本: v0.0.12
- Dockerfile中包含Playwright浏览器安装优化
- 多阶段构建减少镜像体积
- 运行时阶段确保浏览器正确安装