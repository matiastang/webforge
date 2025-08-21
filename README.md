<!--
 * @Author: matiastang
 * @Date: 2024-09-27 14:53:02
 * @LastEditors: matiastang
 * @LastEditTime: 2025-08-20 19:44:17
 * @FilePath: /webforge/README.md
 * @Description: WebForge README
-->
# WebForge

## 简介

`WebForge`是基于`Python`的`FastAPI`框架开发的网页工具项目。实现了：

* 网页转Word
* 网页转PDF

## 环境

* `python 3.12.3`

## 安装依赖

* 安装`requirements.txt`依赖
```sh
$ pip3 install -r requirements.txt
```

* 生成依赖
```sh
$ pip3 freeze > requirements.txt
```

**注意** 建议创建虚拟环境导入依赖，避免依赖冲突。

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

## 依赖

* `fastapi`引入`FastAPI`
* `uvicorn`引入`uvicorn`，用于启动`ASGI`服务。生产环境可以使用 ['Uvicorn[*]'](https://www.uvicorn.org) 或者 ['Hypercorn[*]'](https://gitlab.com/pgjones/hypercorn)。
* `gunicorn`引入`gunicorn`优化请求并发性能
* `pydantic`引入`pydantic`校验参数
* `pydantic-settings`引入`pydantic_settings`定义配置参数
* `loguru`引入`loguru`日志记录
* `isort`引入`isort`整理头文件
* `flake8 hacking flake8-chart`引入`flake8`、`hacking`、`flake8-chart`格式校验
* `autopep8`引入`autopep8`自动修复
* `pre-commit`引入`pre-commit`实现`git hooks`的提交审核
* `python-dotenv`引入`python-dotenv`保存密钥（可选）
* `python-docx`：生成`Word`文件
* `aiofiles`：异步读取文件
* `oss2`：阿里云`OSS`文件上传
* `beautifulsoup4`：BeautifulSoup 是 Python 中最流行的 HTML/XML 解析库。注意还需要安装浏览器内核`playwright install chromium`。
* `playwright`：playwright是一个用于自动化浏览器操作的库，可以用于网页截图、网页转PDF等操作

```sh
pip3 install fastapi uvicorn pydantic pydantic-settings loguru isort flake8 hacking flake8-chart autopep8 pre-commit gunicorn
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

## 参考

- [FastAPI](https://fastapi.tiangolo.com)

- [uvicorn](http://www.uvicorn.org/settings/)

- ['Uvicorn[*]'](https://www.uvicorn.org) 

- ['Hypercorn[*]'](https://gitlab.com/pgjones/hypercorn)