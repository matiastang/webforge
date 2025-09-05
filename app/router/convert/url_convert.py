import base64
import datetime
import io
import os
import re
import shutil
import tempfile
from datetime import timedelta
from enum import Enum
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup, NavigableString, Tag
from docx import Document
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.image.exceptions import UnrecognizedImageError
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, RGBColor
from fastapi import APIRouter
from loguru import logger
from playwright.async_api import Error as PlaywrightError
from playwright.async_api import TimeoutError as PlaywrightTimeoutError
from playwright.async_api import async_playwright
from pydantic import BaseModel, Field

from app.config import appSettings
from app.types.response.http_response import HttpResponse, ResponseFail, ResponseSuccess
from app.utils.file_util import random_file_name, save_local_file
from app.utils.minio_util import check_minio_connection, get_presigned_url, save_minio_file
from app.utils.oss_util import check_oss_connection, get_object_url, save_oss_file

SAVE_FILE_DIR = appSettings.save_file_dir

# 路由
router = APIRouter(
    prefix="/api/convert",
    tags=["api_convert"],
)

# 设备信息
devices = {
    "iphone": {
        "width": 390,
        "height": 844,
    },
    "ipad": {
        "width": 834,
        "height": 1194,
    },
    "pc": {
        "width": 1366,
        "height": 768,
    },
    "qhd": {
        "width": 2560,
        "height": 1440,
    },
    "square": {
        "width": 1080,
        "height": 1080,
    },
    "landscape": {
        "width": 1920,
        "height": 1080,
    },
    "portrait": {
        "width": 1080,
        "height": 1920,
    }
}


class FileType(str, Enum):
    """
    文件类型枚举类，用于定义支持的文件类型

    Args:
        str (_type_): _description_
        Enum (_type_): _description_
    """
    PDF = "pdf"
    DOCX = "docx"


class StorageType(str, Enum):
    """
    存储类型枚举类，用于定义支持的存储类型
    """
    LOCAL = "local"
    MINIO = "minio"
    OSS = "oss"


class ConvertBody(BaseModel):
    """
    转换请求体模型类，用于定义转换请求的数据结构
    继承自BaseModel，提供数据验证和序列化功能
    """
    url: str = Field(min_length=1)  # 目标URL字符串，最小长度为1
    fileType: FileType = FileType.PDF  # 目标文件类型，默认为PDF
    viewport: str = "landscape"
    name: str | None = None  # 文件名，默认为None
    storageType: StorageType = StorageType.LOCAL  # 存储类型，默认为本地存储
    storagePath: str | None = None  # 存储路径，默认为None（存储在bucket根目录）


@router.post("/url")
async def convert_file(body: ConvertBody) -> HttpResponse:
    """
    Convert HTML to PDF or DOCX.

    Args:
        body (ConvertBody): body

    Returns:
        HttpResponse: response
    """
    url = body.url
    file_type = body.fileType
    viewport = body.viewport
    name = body.name
    storage_type = body.storageType
    storage_path = body.storagePath
    logger.info(f"url_convert: {url}, {file_type}, {viewport}, {name}, {storage_type}, {storage_path}")

    if file_type == FileType.PDF:
        file_bytes = await convert_html_to_pdf(url, viewport=viewport)
        ext = "pdf"
        file_name = random_file_name(ext, name)

        # 根据存储类型选择保存方式
        if storage_type == StorageType.MINIO:
            # 构建存储路径：自定义路径或默认路径
            object_name = f"{storage_path.rstrip('/')}/{file_name}" if storage_path else file_name
            result = await save_minio_file(file_bytes, object_name, content_type="application/pdf")
            if not result.get("success"):
                return ResponseFail(f"MinIO保存文件失败: {result.get('message', '未知错误')}", code=500)

            # 生成12小时有效期的预签名URL
            presigned_url = get_presigned_url(object_name, expires=timedelta(hours=12))
            if not presigned_url:
                return ResponseFail("生成临时访问链接失败", code=500)

            # 计算过期时间戳（当前时间 + 12小时）
            expires_timestamp = int(datetime.datetime.now().timestamp()) + 43200

            return ResponseSuccess({
                "url": presigned_url,
                "size": result.get("size"),
                "expires_at": expires_timestamp
            })
        elif storage_type == StorageType.OSS:
            # 构建存储路径：自定义路径或默认路径
            object_name = f"{storage_path.rstrip('/')}/{file_name}" if storage_path else file_name
            result = await save_oss_file(file_bytes, object_name, content_type="application/pdf")
            if not result.get("success"):
                return ResponseFail(f"OSS保存文件失败: {result.get('message', '未知错误')}", code=500)

            # 生成12小时有效期的预签名URL (43200秒 = 12小时)
            presigned_url = get_object_url(object_name, expires=43200)
            if not presigned_url:
                return ResponseFail("生成临时访问链接失败", code=500)

            # 计算过期时间戳（当前时间 + 12小时）
            expires_timestamp = int(datetime.datetime.now().timestamp()) + 43200

            return ResponseSuccess({
                "url": presigned_url,
                "size": result.get("size"),
                "expires_at": expires_timestamp
            })
        else:
            # 构建本地存储路径：自定义路径或默认根目录
            if storage_path:
                # 有自定义路径时，构建完整的文件路径
                local_file_path = f"{storage_path.rstrip('/')}/{file_name}"
            else:
                # 没有自定义路径时，直接使用文件名
                local_file_path = file_name

            status = await save_local_file(file_bytes, local_file_path, ext)
            if not status:
                return ResponseFail("本地保存文件失败", code=500)

            # 返回本地文件的API访问地址
            file_stream_url = f"/api/file/stream/{local_file_path}"
            return ResponseSuccess({
                "url": file_stream_url
            })

    elif file_type == FileType.DOCX:
        media_dir = tempfile.mkdtemp(prefix='media_')
        raw_html, _ = await render_url_page(url)
        full_html = generate_images_flexible(raw_html, media_dir, url)
        file_bytes = convert_html_to_docx(full_html, viewport)
        ext = "docx"
        file_name = random_file_name(ext, name)

        # 根据存储类型选择保存方式
        if storage_type == StorageType.MINIO:
            content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            # 构建存储路径：自定义路径或默认路径
            object_name = f"{storage_path.rstrip('/')}/{file_name}" if storage_path else file_name
            result = await save_minio_file(file_bytes, object_name, content_type=content_type)
            shutil.rmtree(media_dir)

            if not result.get("success"):
                return ResponseFail(f"MinIO保存文件失败: {result.get('message', '未知错误')}", code=500)

            # 生成12小时有效期的预签名URL
            presigned_url = get_presigned_url(object_name, expires=timedelta(hours=12))
            if not presigned_url:
                return ResponseFail("生成临时访问链接失败", code=500)

            # 计算过期时间戳（当前时间 + 12小时）
            expires_timestamp = int(datetime.datetime.now().timestamp()) + 43200

            return ResponseSuccess({
                "url": presigned_url,
                "size": result.get("size"),
                "expires_at": expires_timestamp
            })
        elif storage_type == StorageType.OSS:
            content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            # 构建存储路径：自定义路径或默认路径
            object_name = f"{storage_path.rstrip('/')}/{file_name}" if storage_path else file_name
            result = await save_oss_file(file_bytes, object_name, content_type=content_type)
            shutil.rmtree(media_dir)

            if not result.get("success"):
                return ResponseFail(f"OSS保存文件失败: {result.get('message', '未知错误')}", code=500)

            # 生成12小时有效期的预签名URL (43200秒 = 12小时)
            presigned_url = get_object_url(object_name, expires=43200)
            if not presigned_url:
                return ResponseFail("生成临时访问链接失败", code=500)

            # 计算过期时间戳（当前时间 + 12小时）
            expires_timestamp = int(datetime.datetime.now().timestamp()) + 43200

            return ResponseSuccess({
                "url": presigned_url,
                "size": result.get("size"),
                "expires_at": expires_timestamp
            })
        else:
            # 构建本地存储路径：自定义路径或默认根目录
            if storage_path:
                # 有自定义路径时，构建完整的文件路径
                local_file_path = f"{storage_path.rstrip('/')}/{file_name}"
            else:
                # 没有自定义路径时，直接使用文件名
                local_file_path = file_name

            status = await save_local_file(file_bytes, local_file_path, ext)
            shutil.rmtree(media_dir)

            if not status:
                return ResponseFail("本地保存文件失败", code=500)

            # 返回本地文件的API访问地址
            file_stream_url = f"/api/file/stream/{local_file_path}"
            return ResponseSuccess({
                "url": file_stream_url
            })

    else:
        return ResponseFail("Unsupported fileType", code=400)


@router.get("/health/minio")
async def check_minio_health() -> HttpResponse:
    """
    检查MinIO连接状态

    Returns:
        HttpResponse: MinIO连接状态
    """
    is_connected = check_minio_connection()
    if is_connected:
        return ResponseSuccess({
            "status": "healthy",
            "message": "MinIO连接正常",
            "timestamp": datetime.datetime.now().isoformat()
        })
    else:
        return ResponseFail("MinIO连接失败", code=503)


@router.get("/health/oss")
async def check_oss_health() -> HttpResponse:
    """
    检查OSS连接状态

    Returns:
        HttpResponse: OSS连接状态
    """
    is_connected = check_oss_connection()
    if is_connected:
        return ResponseSuccess({
            "status": "healthy",
            "message": "OSS连接正常",
            "timestamp": datetime.datetime.now().isoformat()
        })
    else:
        return ResponseFail("OSS连接失败", code=503)


@router.get("/health/storage")
async def check_all_storage_health() -> HttpResponse:
    """
    检查所有存储服务的连接状态

    Returns:
        HttpResponse: 所有存储服务状态
    """
    storage_status = {
        "local": {"status": "healthy", "message": "本地存储正常"},
        "minio": {"status": "unknown", "message": "未检查"},
        "oss": {"status": "unknown", "message": "未检查"}
    }

    # 检查MinIO
    if check_minio_connection():
        storage_status["minio"] = {"status": "healthy", "message": "MinIO连接正常"}
    else:
        storage_status["minio"] = {"status": "unhealthy", "message": "MinIO连接失败"}

    # 检查OSS
    if check_oss_connection():
        storage_status["oss"] = {"status": "healthy", "message": "OSS连接正常"}
    else:
        storage_status["oss"] = {"status": "unhealthy", "message": "OSS连接失败"}

    # 计算整体健康状态
    all_healthy = all(
        status["status"] == "healthy"
        for status in storage_status.values()
    )

    result = {
        "overall_status": "healthy" if all_healthy else "partial",
        "storage_services": storage_status,
        "timestamp": datetime.datetime.now().isoformat()
    }

    return ResponseSuccess(result)


def convert_html_to_docx(html: str, viewport: str = "landscape") -> bytes:
    # viewport_px = devices.get(viewport)['width']
    # max_width = Inches(viewport_px / 96)  # 暂时注释，后续可用于图片宽度控制
    soup = BeautifulSoup(html, 'html.parser')

    # 删除常见的非正文区域
    for selector in ['header', 'footer', 'nav', 'aside', '.sidebar', '.navbar', '#menu', '#sidebar']:
        for tag in soup.select(selector):
            tag.decompose()

    # 提取 <main> 标签为主内容容器
    main = soup.find("main")
    content_root = main if main else (soup.body or soup)

    doc = Document()
    normal = doc.styles['Normal']
    normal.font.name = '宋体'
    normal._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    normal.font.color.rgb = RGBColor(0, 0, 0)

    def style_run(run, bold=False, color=RGBColor(0, 0, 0)):
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        run.font.color.rgb = color
        run.font.bold = bold

    def process_table(table_elem: Tag):
        rows = table_elem.find_all('tr')
        if not rows:
            return

        # 计算总列数（考虑colspan）
        def calc_max_cols(rows):
            max_cols = 0
            for row in rows:
                count = 0
                for cell in row.find_all(['td', 'th']):
                    colspan = int(cell.get('colspan', 1))
                    count += colspan
                max_cols = max(max_cols, count)
            return max_cols

        n_rows = len(rows)
        n_cols = calc_max_cols(rows)

        table = doc.add_table(rows=n_rows, cols=n_cols)
        table.style = 'Table Grid'

        cell_map = [[None for _ in range(n_cols)] for _ in range(n_rows)]

        for r_idx, row in enumerate(rows):
            cells = row.find_all(['td', 'th'])
            c_idx = 0
            for cell_elem in cells:
                # 找到当前可填位置
                while c_idx < n_cols and cell_map[r_idx][c_idx] is not None:
                    c_idx += 1

                rowspan = int(cell_elem.get('rowspan', 1))
                colspan = int(cell_elem.get('colspan', 1))

                start_cell = table.cell(r_idx, c_idx)
                text = cell_elem.get_text(strip=True)
                start_cell.text = text

                # 设置样式（只示例 header 背景色和字体）
                if cell_elem.name == 'th':
                    style_attr = cell_elem.get('style', '')
                    match = re.search(r'rgb\(\s*(\d+),\s*(\d+),\s*(\d+)\s*\)', style_attr)
                    if match:
                        r, g, b = map(int, match.groups())
                        hex_color = f"{r:02x}{g:02x}{b:02x}"
                    else:
                        hex_color = "000000"
                    shading_xml = f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'
                    shading = parse_xml(shading_xml)
                    start_cell._tc.get_or_add_tcPr().append(shading)

                    for paragraph in start_cell.paragraphs:
                        for run in paragraph.runs:
                            style_run(run, bold=True, color=RGBColor(255, 255, 255))
                else:
                    for paragraph in start_cell.paragraphs:
                        for run in paragraph.runs:
                            style_run(run)

                # 标记合并单元格
                for i in range(r_idx, r_idx + rowspan):
                    for j in range(c_idx, c_idx + colspan):
                        cell_map[i][j] = start_cell

                # 合并右侧
                if colspan > 1:
                    start_cell.merge(table.cell(r_idx, c_idx + colspan - 1))
                # 合并下方
                if rowspan > 1:
                    start_cell.merge(table.cell(r_idx + rowspan - 1, c_idx))

                c_idx += 1  # 移动到下一个单元格

        doc.add_paragraph()  # 添加空段落以分隔表格

    def process_element(elem):
        if isinstance(elem, NavigableString):
            text = elem.strip()
            if text:
                p = doc.add_paragraph(text)
                style_run(p.runs[0])
            return
        if not isinstance(elem, Tag) or elem.name in ['script', 'style']:
            return
        tag = elem.name.lower()
        if tag in [f'h{i}' for i in range(1, 7)]:
            level = int(tag[1]) - 1
            p = doc.add_heading(elem.get_text(strip=True), level=level)
            for run in p.runs:
                style_run(run)
        elif tag == 'p':
            p = doc.add_paragraph()
            for child in elem.children:
                if isinstance(child, NavigableString):
                    run = p.add_run(child.strip())
                    style_run(run)
                elif child.name == 'img':
                    src = child.get('src')
                    if src and os.path.exists(src):
                        p = doc.add_paragraph()
                        p.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
                        run = p.add_run()
                        run.add_picture(src, width=Inches(6))

                else:
                    run = p.add_run(child.get_text(strip=True))
                    style_run(run)
        elif tag in ['ul', 'ol']:
            style_name = 'List Bullet' if tag == 'ul' else 'List Number'
            for li in elem.find_all('li', recursive=False):
                p = doc.add_paragraph(li.get_text(strip=True), style=style_name)
                for run in p.runs:
                    style_run(run)
        elif tag == 'img':
            src = elem.get('src')
            if not src or not os.path.exists(src):
                return

            ext = os.path.splitext(src)[1].lower()
            if ext not in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp']:
                return

            try:
                p_img = doc.add_paragraph()
                p_img.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
                run_img = p_img.add_run()
                run_img.add_picture(src, width=Inches(6))

            except UnrecognizedImageError:
                return
            except Exception:
                return

        elif tag == 'table':
            process_table(elem)
        else:
            for child in elem.children:
                process_element(child)

    for elem in content_root.children:
        process_element(elem)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


async def render_url_page(url: str, timeout: int = 60000) -> tuple[str, int]:
    """
    异步渲染页面，将 Blob 图像转换为 Data URI，将表头背景色内联，并返回 HTML 与页面宽度（像素）

    参数:
        url: 要渲染的网页URL
        timeout: 操作超时时间（毫秒）

    返回:
        (html_content, viewport_width)
    """
    async with async_playwright() as pw:
        logger.info('正在启动浏览器')
        browser = await pw.chromium.launch(
            headless=True,
            args=[
                "--disable-gpu",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--font-family='Microsoft YaHei', sans-serif",
                "--disable-font-subpixel-positioning",
                "--font-render-hinting=none",
                "--disable-software-rasterizer",
                "--single-process"
            ],
            timeout=timeout
        )
        logger.info('浏览器启动成功')

        async with await browser.new_context(
            viewport={
                "width": 1920,
                "height": 1080,
            },
            user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/91.0.4472.124 Safari/537.36"),
        ) as context:
            page = await context.new_page()
            logger.info(f'正在访问页面: {url}')

            try:
                # 导航到目标URL
                await page.goto(
                    url,
                    timeout=timeout,
                    wait_until="networkidle"
                )
                logger.info('页面加载完成')

                # 等待额外的网络请求完成
                await page.wait_for_load_state("networkidle")

                # 滚动到底部并等待
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight);")
                await page.wait_for_timeout(1000)  # 等待1秒让内容加载

                # 转换Blob图像为Data URI
                await convert_blob_images(page)

                # 内联表头背景色
                await inline_table_header_colors(page)

                # 获取视口宽度
                viewport_width = await page.evaluate("document.documentElement.clientWidth")

                # 获取最终HTML内容
                html = await page.content()

                return html, viewport_width

            except Exception as e:
                logger.error(f"页面渲染失败: {str(e)}")
                # 截取错误页面截图以便调试
                await page.screenshot(path="error_screenshot.png", full_page=True)
                return f"<html><body><h1>Error: {str(e)}</h1></body></html>", 1024
            finally:
                logger.info('关闭页面')
                await page.close()


async def convert_blob_images(page):
    """将Blob图像转换为Data URI"""
    await page.evaluate("""
    async () => {
        const convertBlobToDataURI = async (img) => {
            try {
                if (!img.src.startsWith('blob:')) return;

                const canvas = document.createElement('canvas');
                canvas.width = img.naturalWidth;
                canvas.height = img.naturalHeight;
                const ctx = canvas.getContext('2d');
                ctx.drawImage(img, 0, 0);

                // 使用Promise包装的toDataURL
                return new Promise((resolve) => {
                    const dataURL = canvas.toDataURL();
                    resolve(dataURL);
                });
            } catch (error) {
                console.error('Image conversion failed:', error);
                return img.src; // 返回原始src
            }
        };

        const images = Array.from(document.querySelectorAll('img'));
        for (const img of images) {
            if (img.src.startsWith('blob:')) {
                const dataUrl = await convertBlobToDataURI(img);
                if (dataUrl) img.src = dataUrl;
            }
        }
    }
    """)


async def inline_table_header_colors(page):
    """内联表头背景色（增强版）"""
    await page.evaluate(r"""
    () => {
        function rgbToHex(rgb) {
            if (!rgb) return null;

            // 增强的正则表达式，支持多种格式
            const regex = /rgba?\((\d+%?)\s*,\s*(\d+%?)\s*,\s*(\d+%?)(?:\s*,\s*(\d+%?))?\)/i;
            const match = rgb.match(regex);
            if (!match) return null;

            // 转换 RGB 值（处理百分比和数字）
            const normalize = (val) => {
                if (val.includes('%')) {
                    return Math.round(parseFloat(val) * 2.55);
                }
                return parseInt(val);
            };

            const r = normalize(match[1]);
            const g = normalize(match[2]);
            const b = normalize(match[3]);

            // 转换为十六进制
            const rHex = r.toString(16).padStart(2, '0');
            const gHex = g.toString(16).padStart(2, '0');
            const bHex = b.toString(16).padStart(2, '0');
            return `#${rHex}${gHex}${bHex}`;
        }

        // 处理所有表头单元格
        document.querySelectorAll('th').forEach(cell => {
            const bg = window.getComputedStyle(cell).backgroundColor;

            // 跳过透明背景
            if (['rgba(0, 0, 0, 0)', 'transparent', 'inherit'].includes(bg)) {
                return;
            }

            const hexColor = rgbToHex(bg);
            if (hexColor) {
                cell.style.backgroundColor = hexColor;
            } else {
                console.warn('Failed to convert color:', bg);
            }
        });
    }
    """)


def generate_images_flexible(html: str, media_dir: str, base_url: str) -> str:
    os.makedirs(media_dir, exist_ok=True)
    soup = BeautifulSoup(html, 'html.parser')
    img_count = 0

    for img in soup.find_all('img'):
        src = img.get('src', '').strip()
        if not src:
            continue

        # 统一为绝对路径
        full_src = urljoin(base_url, src)
        filename = None

        try:
            if full_src.startswith('http'):
                resp = requests.get(full_src, timeout=10)
                if resp.status_code == 200:
                    # 尝试提取扩展名，保底为 jpg
                    ext_match = re.search(r'\.([a-zA-Z0-9]{2,5})(\?|$)', full_src)
                    ext = ext_match.group(1).lower() if ext_match else 'jpg'
                    filename = f"img_{img_count}.{ext}"
                    path = os.path.join(media_dir, filename)
                    with open(path, 'wb') as f:
                        f.write(resp.content)
            elif full_src.startswith('data:image'):
                header, b64 = full_src.split(',', 1)
                ext = header.split('/')[1].split(';')[0]
                filename = f"img_{img_count}.{ext}"
                path = os.path.join(media_dir, filename)
                with open(path, 'wb') as f:
                    f.write(base64.b64decode(b64))
        except Exception as e:
            print(f"Error processing image {full_src}: {e}")
            continue

        if filename:
            img['src'] = os.path.join(media_dir, filename)
            img_count += 1

    return str(soup)


def generate_images(html: str, media_dir: str) -> str:
    """
    生成图片

    Args:
        html (str): _description_
        media_dir (str): _description_

    Returns:
        str: _description_
    """
    os.makedirs(media_dir, exist_ok=True)
    soup = BeautifulSoup(html, 'html.parser')
    img_count = 0
    for img in soup.find_all('img'):
        src = img.get('src', '')
        filename = None
        if src.startswith('http'):
            resp = requests.get(src, timeout=10)
            if resp.status_code == 200:
                ext = src.split('.')[-1].split('?')[0]
                filename = f"img_{img_count}.{ext}"
                path = os.path.join(media_dir, filename)
                with open(path, 'wb') as f:
                    f.write(resp.content)
        elif src.startswith('data:image'):
            header, b64 = src.split(',', 1)
            ext = header.split('/')[1].split(';')[0]
            filename = f"img_{img_count}.{ext}"
            path = os.path.join(media_dir, filename)
            with open(path, 'wb') as f:
                f.write(base64.b64decode(b64))
        if filename:
            img['src'] = os.path.join(media_dir, filename)
            img_count += 1
    return str(soup)


async def convert_html_to_pdf(url: str, *, viewport: str = "landscape", timeout: int = 60000) -> bytes:
    """
    使用 Playwright 异步将 HTML 转换为 PDF

    参数:
        url: 要转换的网页 URL
        viewport: 视口尺寸配置（portrait, landscape, desktop, tablet, mobile）

    返回:
        PDF 文件的字节内容
    """
    logger.info(f"开始转换 {url} 到 PDF，使用 {viewport} 视图")

    # 获取视口配置
    viewport_size = devices.get(viewport, devices["landscape"])

    async with async_playwright() as p:
        try:
            # 启动浏览器
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--single-process"
                ],
                timeout=timeout
            )

            # 创建上下文
            context = await browser.new_context(
                viewport=viewport_size,
                user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                            "AppleWebKit/537.36 (KHTML, like Gecko) "
                            "Chrome/91.0.4472.124 Safari/537.36")
            )

            # 创建页面
            page = await context.new_page()

            # 导航到 URL
            logger.info(f"导航到页面: {url}")
            await page.goto(
                url,
                wait_until="networkidle",
                timeout=timeout
            )
            logger.info("页面加载完成")

            # 添加打印样式
            logger.info("添加打印样式")
            css = """
            @media print {
              img {
                max-width: 100% !important;
                height: auto !important;
              }
              a {
                text-decoration: underline !important;
                color: #0066cc !important;
              }
              .no-print {
                display: none !important;
              }
            }
            """
            await page.add_style_tag(content=css)

            # 等待额外内容加载
            await page.wait_for_timeout(timeout)  # 等待潜在动态内容

            # 生成 PDF
            logger.info("生成 PDF")
            pdf_content = await page.pdf(
                format="A4",
                print_background=True,
                margin={
                    "top": "15mm",
                    "bottom": "15mm",
                    "left": "10mm",
                    "right": "10mm"
                },
                scale=0.85,
                display_header_footer=False,
                prefer_css_page_size=True
            )

            logger.info(f"PDF 生成成功，大小: {len(pdf_content) / 1024:.2f} KB")
            return pdf_content

        except Exception as main_ex:
            logger.error(f"转换到 PDF 失败: {str(main_ex)}")

            # 截取错误页面截图便于调试
            screenshot_success = False
            screenshot_error = None
            try:
                save_name = f"pdf_error_screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                save_path = Path(SAVE_FILE_DIR) / save_name
                await page.screenshot(
                    path=save_path,
                    full_page=True,
                    timeout=5000,  # 设置超时避免阻塞
                )
                logger.info("已保存错误页面截图: pdf_error_screenshot.png")
                screenshot_success = True
            except PlaywrightTimeoutError as to_ex:
                logger.error(f"截图超时: {str(to_ex)}")
                screenshot_error = str(to_ex)
            except PlaywrightError as pw_ex:
                logger.error(f"Playwright 截图错误: {str(pw_ex)}")
                screenshot_error = str(pw_ex)
            except OSError as os_ex:
                logger.error(f"文件保存错误: {str(os_ex)}")
                screenshot_error = str(os_ex)
            except Exception as screenshot_ex:
                logger.error(f"未知截图错误: {str(screenshot_ex)}")
                screenshot_error = str(screenshot_ex)

            # 返回错误信息 PDF，包含截图状态信息
            error_details = {
                "main_error": str(main_ex),
                "screenshot_error": screenshot_error,
                "screenshot_saved": screenshot_success,
                "url": url
            }

            # 返回空 PDF 或错误信息 PDF
            return await generate_error_pdf(str(error_details))
        finally:
            # 确保资源被正确关闭
            logger.info("清理资源...")
            try:
                if 'page' in locals() and page is not None:
                    await page.close()
                if 'context' in locals() and context is not None:
                    await context.close()
                if 'browser' in locals() and browser is not None:
                    await browser.close()
            except Exception as e:
                logger.error(f"资源清理失败: {str(e)}")


async def generate_error_pdf(error_message: str) -> bytes:
    """生成包含错误信息的 PDF"""
    from io import BytesIO

    from reportlab.pdfgen import canvas

    buffer = BytesIO()
    c = canvas.Canvas(buffer)

    # 设置标题
    c.setFont("Helvetica-Bold", 18)
    c.drawString(72, 750, "PDF 转换错误")

    # 添加错误信息
    c.setFont("Helvetica", 12)
    text = c.beginText(72, 700)
    text.textLines(f"转换过程中发生错误：\n{error_message}\n\n请检查源网站是否可访问。")
    c.drawText(text)

    # 添加联系方式
    c.setFont("Helvetica-Oblique", 10)
    c.drawString(72, 50, "技术支持: support@example.com")

    c.showPage()
    c.save()

    pdf_bytes = buffer.getvalue()
    buffer.close()

    logger.warning(f"生成了错误信息 PDF (大小: {len(pdf_bytes) / 1024:.2f} KB)")
    return pdf_bytes
