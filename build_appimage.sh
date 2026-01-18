#!/bin/bash
# 打包 PasteMD 为 AppImage

APP_NAME="PasteMD"
APP_VERSION="1.0.0"

echo "创建 AppDir 结构..."
mkdir -p AppDir/usr/bin
mkdir -p AppDir/usr/share/applications
mkdir -p AppDir/usr/share/icons/hicolor/256x256/apps

# 复制应用
cp pastemd_tray.py AppDir/usr/bin/pastemd-tray
chmod +x AppDir/usr/bin/pastemd-tray

# 安装 Python 依赖到 AppDir
pip install --target=AppDir/usr/lib/python3/dist-packages pystray Pillow beautifulsoup4 lxml

# 创建桌面文件
cat > AppDir/usr/share/applications/pastemd.desktop <<EOF
[Desktop Entry]
Type=Application
Name=PasteMD
Comment=Markdown to Word converter with formula support
Exec=pastemd-tray
Icon=pastemd
Categories=Utility;
Terminal=false
EOF

# 创建图标（使用 Python 生成）
python3 -c "
from PIL import Image, ImageDraw
size = 256
img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)
draw.ellipse([10, 10, size-10, size-10], fill='#4a90d9', outline='#3a7bc8', width=4)
doc_left = size//4
doc_top = size//4
doc_right = size*3//4
doc_bottom = size*3//4
draw.rounded_rectangle([doc_left, doc_top, doc_right, doc_bottom], radius=8, fill='white', outline='#e0e0e0', width=2)
img.save('AppDir/usr/share/icons/hicolor/256x256/apps/pastemd.png')
"

# 创建 AppRun
cat > AppDir/AppRun <<'EOF'
#!/bin/bash
SELF=$(readlink -f "$0")
HERE=${SELF%/*}
export PATH="${HERE}/usr/bin:${PATH}"
export PYTHONPATH="${HERE}/usr/lib/python3/dist-packages:${PYTHONPATH}"
exec python3 "${HERE}/usr/bin/pastemd-tray" "$@"
EOF
chmod +x AppDir/AppRun

# 下载 appimagetool
if [ ! -f appimagetool ]; then
    echo "下载 appimagetool..."
    wget -q https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage -O appimagetool
    chmod +x appimagetool
fi

# 构建 AppImage
echo "构建 AppImage..."
./appimagetool AppDir ${APP_NAME}-${APP_VERSION}-x86_64.AppImage

echo "完成！AppImage: ${APP_NAME}-${APP_VERSION}-x86_64.AppImage"
echo ""
echo "使用方法："
echo "  chmod +x ${APP_NAME}-${APP_VERSION}-x86_64.AppImage"
echo "  ./${APP_NAME}-${APP_VERSION}-x86_64.AppImage"
