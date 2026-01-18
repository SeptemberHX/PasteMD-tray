#!/bin/bash
# 打包 PasteMD Tray 为可执行文件

echo "=== PasteMD Tray 打包工具 ==="
echo ""

# 检查依赖
echo "检查系统依赖..."
PANDOC_PATH=$(which pandoc)
XCLIP_PATH=$(which xclip)

if [ -z "$PANDOC_PATH" ]; then
    echo "警告：未找到 pandoc，请安装: sudo apt install pandoc"
    read -p "是否继续打包（用户需自行安装 pandoc）? [y/N] " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
else
    echo "✓ 找到 pandoc: $PANDOC_PATH"
fi

if [ -z "$XCLIP_PATH" ]; then
    echo "警告：未找到 xclip，请安装: sudo apt install xclip"
    read -p "是否继续打包（用户需自行安装 xclip）? [y/N] " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
else
    echo "✓ 找到 xclip: $XCLIP_PATH"
fi

echo ""
echo "检查 PyInstaller..."
if ! command -v pyinstaller &> /dev/null; then
    echo "安装 PyInstaller..."
    pip install pyinstaller
else
    echo "✓ PyInstaller 已安装"
fi

echo ""
echo "打包中（这可能需要几分钟）..."

# 构建参数
ADD_BINARY=""
if [ -n "$PANDOC_PATH" ]; then
    ADD_BINARY="--add-binary=$PANDOC_PATH:."
    echo "  - 打包 pandoc"
fi

pyinstaller --onefile \
    --windowed \
    --name="pastemd-tray" \
    $ADD_BINARY \
    --hidden-import="PIL._tkinter_finder" \
    --hidden-import="PIL.ImageFont" \
    --collect-all="pystray" \
    pastemd_tray.py

echo ""
echo "✓ 完成！可执行文件: dist/pastemd-tray"
echo ""
echo "运行方法："
echo "  ./dist/pastemd-tray"
echo ""
echo "注意："
if [ -z "$ADD_BINARY" ]; then
    echo "  - 用户需要安装 pandoc: sudo apt install pandoc"
fi
echo "  - 用户需要安装 xclip: sudo apt install xclip"
