# PasteMD Tray

轻量级系统托盘工具，一键将 Markdown / AI 对话转换为 WPS 可编辑的富文本（支持数学公式）。

## 功能特性

- ✅ 支持 Markdown 转 Word（DOCX）
- ✅ 支持 AI 对话富文本（ChatGPT、Claude、DeepSeek 等）
- ✅ 数学公式转 Word 原生格式（可编辑）
- ✅ 自动识别内容类型（Markdown / HTML）
- ✅ WPS Linux 完美兼容
- ✅ 系统托盘常驻，点击即转换

## 使用方法

1. 运行 PasteMD Tray（托盘出现蓝色文档图标）
2. 复制内容到剪贴板（Markdown 或 AI 对话）
3. 点击托盘图标
4. 打开 WPS，Ctrl+V 粘贴 → 公式可编辑！

## 安装依赖

### Ubuntu/Debian

```bash
# 系统依赖
sudo apt install xclip pandoc python3-pip

# Python 依赖
pip install -r requirements.txt
```

## 运行

```bash
python3 pastemd_tray.py
```

## 打包发布

### 方案 1: DEB 包（推荐）

DEB 包将 PyInstaller 打包的可执行文件（含所有 Python 依赖）打包进 deb，用户安装时自动装 pandoc 和 xclip。

```bash
# 安装构建工具
sudo apt install build-essential debhelper pyinstaller

# 构建 deb 包（自动先调用 PyInstaller）
chmod +x build_deb.sh
./build_deb.sh

# 生成文件: ../pastemd-tray_1.0.0_amd64.deb
```

**构建流程**：
1. PyInstaller 打包 → `dist/pastemd-tray`（含所有 Python 依赖）
2. deb 打包 → 把可执行文件 + 依赖声明打包

**DEB 包优势**：
- ✅ 自动安装依赖（pandoc、xclip）
- ✅ 不依赖系统 Python 包
- ✅ 系统集成（桌面菜单、卸载）
- ✅ 标准的 Ubuntu/Debian 安装方式
- ✅ 用户只需 `sudo dpkg -i pastemd-tray_1.0.0_amd64.deb`

### 方案 2: PyInstaller（单文件可执行）

```bash
chmod +x build.sh
./build.sh

# 生成文件: dist/pastemd-tray
./dist/pastemd-tray
```

### 方案 3: AppImage（跨发行版）

```bash
chmod +x build_appimage.sh
./build_appimage.sh

# 生成文件: PasteMD-1.0.0-x86_64.AppImage
chmod +x PasteMD-1.0.0-x86_64.AppImage
./PasteMD-1.0.0-x86_64.AppImage
```

## 发布到 GitHub Releases

```bash
# 构建所有格式
./build_deb.sh
./build.sh
./build_appimage.sh

# 创建 Release
gh release create v1.0.0 \
  ../pastemd-tray_1.0.0_all.deb \
  dist/pastemd-tray \
  PasteMD-1.0.0-x86_64.AppImage \
  --title "PasteMD Tray v1.0.0" \
  --notes "初始版本

**功能**：
- Markdown/AI 对话转 WPS 富文本
- 数学公式转 Word 原生格式（可编辑）
- 系统托盘集成

**安装方式**：
- Ubuntu/Debian: 下载 .deb 包，\`sudo dpkg -i pastemd-tray_1.0.0_all.deb\`
- 其他发行版: 下载 .AppImage，\`chmod +x\` 后运行"
```

## 技术原理

1. **读取剪贴板**：xclip 读取 `text/html` 或 `text/plain`
2. **智能识别**：
   - 检测 Markdown 公式标记 `$...$`
   - 检测富文本 HTML 标签（KaTeX、MathML）
3. **Pandoc 转换**：Markdown/HTML → DOCX（OMML 公式）
4. **写入剪贴板**：DOCX → `Kingsoft WPS 9.0 Format` 剪贴板格式
5. **WPS 识别**：粘贴时提取 OMML，公式可编辑

## 依赖

- Python 3.8+
- Pandoc
- xclip
- pystray, Pillow, BeautifulSoup4, lxml

## 许可证

MIT License

## 参考

基于 [PasteMD](https://github.com/MagicianEssen/PasteMD) 原理实现的 Linux 版本。
