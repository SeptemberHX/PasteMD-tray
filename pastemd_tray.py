#!/usr/bin/env python3
"""
PasteMD Tray - 系统托盘工具 (Linux 版)
点击托盘图标：读取剪贴板 → Pandoc 转换 → OMML 写回剪贴板
"""

import os
import re
import sys
import subprocess
import tempfile
import zipfile
import time
from io import BytesIO
from xml.etree import ElementTree as ET

# 托盘图标
import pystray
from PIL import Image, ImageDraw



# 查找 Pandoc（支持 PyInstaller 打包后的路径）
def find_pandoc():
    """查找 Pandoc 可执行文件"""
    # 1. 检查环境变量
    if os.environ.get('PANDOC_PATH'):
        return os.environ.get('PANDOC_PATH')

    # 2. 检查 PyInstaller 打包后的路径（_MEIPASS）
    if getattr(sys, 'frozen', False):
        bundle_dir = sys._MEIPASS
        pandoc_bundled = os.path.join(bundle_dir, 'pandoc')
        if os.path.exists(pandoc_bundled):
            return pandoc_bundled

    # 3. 使用系统 PATH
    return 'pandoc'

PANDOC_PATH = find_pandoc()

# 防重复点击
last_process_time = 0
COOLDOWN_SECONDS = 5


# 全局托盘图标对象
_tray_icon = None

# 记录最近处理过的内容（防止重复处理）
_last_processed_hash = None


def notify(message: str, timeout_ms: int = 2000):
    """显示系统通知

    Args:
        message: 通知内容
        timeout_ms: 通知显示时长（毫秒）
    """
    try:
        subprocess.run(
            ['notify-send', '-a', 'PasteMD', '-t', str(timeout_ms), 'PasteMD', message],
            timeout=2, stderr=subprocess.DEVNULL, check=False
        )
    except:
        pass




def get_clipboard_targets() -> list[str]:
    """获取剪贴板中所有可用的格式类型"""
    try:
        result = subprocess.run(
            ['xclip', '-selection', 'clipboard', '-t', 'TARGETS', '-o'],
            capture_output=True, timeout=5, text=True
        )
        if result.returncode == 0:
            return result.stdout.strip().split('\n')
        return []
    except:
        return []


def is_office_content() -> bool:
    """检测剪贴板内容是否来自 Office 软件（WPS/Word/LibreOffice）"""
    targets = get_clipboard_targets()
    # Office 软件特有的格式标识
    office_formats = [
        'application/x-openoffice',
        'application/vnd.oasis.opendocument',
        'application/vnd.openxmlformats-officedocument',
        'application/msword',
        'Kingsoft WPS',
        'application/rtf',
    ]
    return any(fmt in target for target in targets for fmt in office_formats)


def is_rendered_html(html_content: str) -> bool:
    """检测 HTML 是否是已渲染的内容（来自浏览器渲染或 Office 软件）"""
    if not html_content:
        return False

    html_lower = html_content.lower()

    # Office 软件的特征标记
    office_markers = [
        'mso-',  # Microsoft Office
        'urn:schemas-microsoft-com',
        'xmlns:w=',
        'xmlns:o=',
        '<o:p>',
        'class=mso',
        'libcalc',  # LibreOffice Calc
        'libreoffice',
        'openoffice',
    ]

    # 浏览器渲染后的特征（复杂的样式和布局）
    rendered_markers = [
        'data-rendered',
        'rendered-content',
        'style="position:',
        'display:block',
        'font-family:',
    ]

    # 检查是否有 Office 标记
    has_office_markers = any(marker in html_lower for marker in office_markers)

    # 检查是否有复杂的渲染样式（至少3个渲染标记）
    rendered_count = sum(1 for marker in rendered_markers if marker in html_lower)
    has_many_rendered = rendered_count >= 3

    return has_office_markers or has_many_rendered


def compute_content_hash(content: str) -> str:
    """计算内容的哈希值"""
    import hashlib
    return hashlib.md5(content.encode('utf-8')).hexdigest()


def get_clipboard_html() -> str | None:
    """读取剪贴板的 HTML 内容"""
    try:
        result = subprocess.run(
            ['xclip', '-selection', 'clipboard', '-t', 'text/html', '-o'],
            capture_output=True, timeout=5
        )
        if result.returncode == 0 and result.stdout:
            return result.stdout.decode('utf-8', errors='ignore')
    except Exception as e:
        print(f"读取 HTML 失败: {e}")
    return None


def get_clipboard_text() -> str | None:
    """读取剪贴板的纯文本"""
    try:
        result = subprocess.run(
            ['xclip', '-selection', 'clipboard', '-o'],
            capture_output=True, timeout=5
        )
        if result.returncode == 0 and result.stdout:
            return result.stdout.decode('utf-8', errors='ignore')
    except Exception as e:
        print(f"读取文本失败: {e}")
    return None


def clean_html_for_conversion(html_text: str) -> str:
    """
    清理 KaTeX/MathJax 渲染的 HTML，保留 MathML
    """
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html_text, 'lxml')

        # 处理 KaTeX：保留 <math>，删除 .katex-html
        for katex_el in soup.find_all(class_='katex'):
            math_el = katex_el.find('math')
            if math_el:
                katex_el.replace_with(math_el)
            else:
                katex_html = katex_el.find(class_='katex-html')
                if katex_html:
                    katex_html.decompose()

        # 处理 MathJax
        for el in soup.find_all(class_='mjx-assistive-mml'):
            el.decompose()

        return str(soup)
    except ImportError:
        # 没有 BeautifulSoup，用正则
        html_text = re.sub(
            r'<span[^>]*class=["\'][^"\']*katex-html[^"\']*["\'][^>]*>.*?</span>(?=\s*</span>)',
            '', html_text, flags=re.DOTALL | re.IGNORECASE
        )
        return html_text


def convert_to_docx(content: str, is_html: bool = False) -> bytes:
    """用 Pandoc 转换为 DOCX"""
    suffix = '.html' if is_html else '.md'

    with tempfile.NamedTemporaryFile(mode='w', suffix=suffix, delete=False, encoding='utf-8') as f:
        f.write(content)
        input_file = f.name

    output_file = tempfile.mktemp(suffix='.docx')

    try:
        cmd = [
            PANDOC_PATH,
            input_file,
            '-o', output_file,
            '-f', 'html' if is_html else 'markdown+tex_math_dollars+raw_tex',
            '--wrap=none'
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

        if result.returncode != 0:
            raise Exception(f"Pandoc error: {result.stderr}")

        with open(output_file, 'rb') as f:
            return f.read()

    finally:
        if os.path.exists(input_file):
            os.unlink(input_file)
        if os.path.exists(output_file):
            os.unlink(output_file)


def extract_omml_html(docx_bytes: bytes) -> str:
    """从 DOCX 提取内容，生成带 OMML 的 Word 风格 HTML"""

    with zipfile.ZipFile(BytesIO(docx_bytes), 'r') as zf:
        doc_xml = zf.read('word/document.xml').decode('utf-8')

    namespaces = {
        'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
        'm': 'http://schemas.openxmlformats.org/officeDocument/2006/math',
    }

    for prefix, uri in namespaces.items():
        ET.register_namespace(prefix, uri)

    root = ET.fromstring(doc_xml)

    html_parts = []
    html_parts.append('''<html xmlns:o="urn:schemas-microsoft-com:office:office"
xmlns:w="urn:schemas-microsoft-com:office:word"
xmlns:m="http://schemas.microsoft.com/office/2004/12/omml">
<head><meta charset="utf-8"></head>
<body>
<!--StartFragment-->''')

    body = root.find('.//w:body', namespaces)
    if body is None:
        return None

    for para in body.findall('.//w:p', namespaces):
        para_html = '<p>'

        for child in para:
            tag = child.tag.split('}')[-1] if '}' in child.tag else child.tag

            if tag == 'r':
                text = ''
                for t in child.findall('.//w:t', namespaces):
                    if t.text:
                        text += t.text
                if text:
                    para_html += text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

            elif tag == 'oMath':
                omml_str = ET.tostring(child, encoding='unicode')
                omml_str = omml_str.replace('{http://schemas.openxmlformats.org/officeDocument/2006/math}', 'm:')
                omml_str = re.sub(r'\s*xmlns:[a-z]+="[^"]*"', '', omml_str)
                para_html += f'<!--[if gte msEquation 12]>{omml_str}<![endif]-->'

            elif tag == 'oMathPara':
                for omath in child.findall('.//m:oMath', namespaces):
                    omml_str = ET.tostring(omath, encoding='unicode')
                    omml_str = omml_str.replace('{http://schemas.openxmlformats.org/officeDocument/2006/math}', 'm:')
                    omml_str = re.sub(r'\s*xmlns:[a-z]+="[^"]*"', '', omml_str)
                    para_html += f'<!--[if gte msEquation 12]>{omml_str}<![endif]-->'

        para_html += '</p>\n'
        html_parts.append(para_html)

    html_parts.append('<!--EndFragment--></body></html>')
    return ''.join(html_parts)


def write_docx_to_clipboard(docx_bytes: bytes):
    """将 DOCX 写入剪贴板（WPS 专有格式）"""
    # WPS Linux 识别这个格式，里面就是 DOCX
    proc = subprocess.Popen(
        ['xclip', '-selection', 'clipboard', '-t', 'Kingsoft WPS 9.0 Format'],
        stdin=subprocess.PIPE
    )
    proc.communicate(docx_bytes)


def process_clipboard():
    """主处理流程：读取剪贴板 → 转换 → 写回"""
    global last_process_time, _last_processed_hash

    try:
        # 1. 读取剪贴板
        html_content = get_clipboard_html()
        text_content = get_clipboard_text()

        if not text_content:
            notify("剪贴板为空")
            print("剪贴板为空")
            return

        # 2. 检测是否来自 Office 软件（已经是渲染后的内容）
        targets = get_clipboard_targets()
        print(f"剪贴板格式: {', '.join(targets[:5])}...")

        if is_office_content():
            notify("检测到 Office 内容，无需转换")
            print("检测到来自 Office 软件的内容，跳过处理")
            return

        # 3. 检测 HTML 是否已经是渲染后的内容
        if html_content and is_rendered_html(html_content):
            notify("检测到已渲染内容，无需转换")
            print("检测到已渲染的 HTML 内容，跳过处理")
            return

        # 4. 检测是否重复处理相同内容
        content_hash = compute_content_hash(text_content)
        if content_hash == _last_processed_hash:
            notify("内容已处理过，无需重复转换")
            print("检测到重复内容，跳过处理")
            return

        # 优先判断：text/plain 里是否有 Markdown 公式标记
        has_markdown_math = False
        if text_content:
            has_markdown_math = bool(re.search(r'\$[^\$]+\$', text_content))

        # 检测是否是富文本 HTML（含 MathML、KaTeX 等）
        is_rich_html = False
        if html_content and '<' in html_content:
            has_math_tags = any(tag in html_content.lower() for tag in
                ['<math', 'katex', 'mathjax', 'mjx-'])
            has_rich_formatting = any(tag in html_content.lower() for tag in
                ['style=', 'class="katex', 'class="mjx'])
            is_rich_html = has_math_tags or has_rich_formatting

        # 决策
        if has_markdown_math:
            content = text_content
            is_html = False
            print("检测到 Markdown 内容（含公式）")
        elif is_rich_html:
            content = clean_html_for_conversion(html_content)
            is_html = True
            print("检测到 HTML 富文本内容")
        else:
            content = text_content
            is_html = False
            print("检测到纯文本/Markdown 内容")

        print(f"内容长度: {len(content)} 字符")

        # Pandoc 转换为 DOCX
        print("Pandoc 转换中...")
        docx_bytes = convert_to_docx(content, is_html)
        print(f"DOCX 大小: {len(docx_bytes)} 字节")

        # 写入剪贴板（WPS 专有格式）
        write_docx_to_clipboard(docx_bytes)

        # 更新处理时间和内容哈希
        last_process_time = time.time()
        _last_processed_hash = content_hash

        notify(f"✓ 转换完成，{COOLDOWN_SECONDS}秒后可再次转换")
        print("✓ 转换成功！可粘贴到 WPS")

    except FileNotFoundError:
        notify("❌ 未找到 Pandoc")
        print("❌ 错误：未找到 Pandoc，请先安装")
    except Exception as e:
        notify(f"❌ {str(e)[:30]}")
        print(f"❌ 错误：{str(e)[:50]}")
        import traceback
        traceback.print_exc()


def create_icon_image():
    """创建托盘图标"""
    size = 64
    image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # 主背景（圆角矩形）
    draw.rounded_rectangle([0, 0, size-1, size-1], radius=12, fill='#4a90d9', outline='#3a7bc8', width=2)

    # 绘制文档图标样式
    doc_left = size//4
    doc_top = size//4
    doc_right = size*3//4
    doc_bottom = size*3//4

    # 白色文档背景
    draw.rounded_rectangle(
        [doc_left, doc_top, doc_right, doc_bottom],
        radius=3,
        fill='white',
        outline='#e0e0e0',
        width=1
    )

    # 文档内的横线（代表文本）
    line_color = '#4a90d9'
    line_y = doc_top + 8
    line_spacing = 5
    for _ in range(3):
        draw.line(
            [doc_left + 4, line_y, doc_right - 4, line_y],
            fill=line_color,
            width=2
        )
        line_y += line_spacing

    # 小的 "MD" 标记
    try:
        from PIL import ImageFont
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 10)
        draw.text((doc_left + 6, doc_bottom - 12), "MD", fill='#ff6b35', font=font)
    except:
        draw.text((doc_left + 6, doc_bottom - 12), "MD", fill='#ff6b35')

    return image


def on_click(icon, item):
    """托盘图标点击事件"""
    global last_process_time

    # 检查是否在冷却时间内
    current_time = time.time()
    time_since_last = current_time - last_process_time

    if time_since_last < COOLDOWN_SECONDS:
        remaining = int(COOLDOWN_SECONDS - time_since_last)
        notify(f"冷却中，请等待 {remaining} 秒")
        print(f"冷却中，还需等待 {remaining} 秒")
        return

    # 执行转换
    process_clipboard()


def on_quit(icon, item):
    """退出"""
    icon.stop()


def main():
    global _tray_icon

    print("PasteMD Tray (Linux) 启动中...")
    print("点击托盘图标：读取剪贴板 → 转换 → 写回剪贴板")
    print("右键托盘图标：退出")
    print("提示：鼠标悬停在图标上可查看实时状态")

    # 检查依赖
    try:
        subprocess.run(['xclip', '-version'], capture_output=True)
        print("xclip: OK")
    except FileNotFoundError:
        print("错误：未找到 xclip！请安装: sudo apt install xclip")
        return

    try:
        result = subprocess.run([PANDOC_PATH, '--version'], capture_output=True, text=True)
        print(f"Pandoc: {result.stdout.split(chr(10))[0]}")
    except FileNotFoundError:
        print("警告：未找到 Pandoc！请安装: sudo apt install pandoc")

    _tray_icon = pystray.Icon(
        "PasteMD",
        create_icon_image(),
        "PasteMD - Click to convert",
        menu=pystray.Menu(
            pystray.MenuItem("Convert Clipboard", on_click, default=True),
            pystray.MenuItem("Quit", on_quit)
        )
    )

    _tray_icon.run()


if __name__ == '__main__':
    main()
