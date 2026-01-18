#!/bin/bash
# 构建 deb 包（包含 PyInstaller 打包步骤）

set -e

echo "=== PasteMD Tray - DEB 包构建工具 ==="
echo ""

# 步骤 1: 生成图标
if [ ! -f pastemd.png ]; then
    echo "步骤 1: 生成图标..."
    python3 create_icon.py
else
    echo "步骤 1: 图标已存在，跳过生成"
fi

echo ""

# 步骤 2: 检查/构建 PyInstaller 可执行文件
if [ ! -f dist/pastemd-tray ]; then
    echo "步骤 2: PyInstaller 打包..."
    if [ ! -f build.sh ]; then
        echo "错误：未找到 build.sh"
        exit 1
    fi
    chmod +x build.sh
    ./build.sh
else
    echo "步骤 2: 已存在 dist/pastemd-tray，跳过 PyInstaller"
fi

echo ""
echo "步骤 3: 构建 deb 包..."

# 检查构建工具
echo "检查构建工具..."
if ! command -v dpkg-buildpackage &> /dev/null; then
    echo "错误：未找到 dpkg-buildpackage"
    echo "请安装: sudo apt install build-essential debhelper"
    exit 1
fi

# 确保文件权限正确
echo "设置文件权限..."
chmod +x debian/rules
chmod +x debian/postinst
chmod +x debian/postrm

# 清理旧构建
echo "清理旧构建..."
rm -rf debian/pastemd-tray
rm -f ../pastemd-tray_*.deb ../pastemd-tray_*.changes ../pastemd-tray_*.buildinfo

# 构建包
echo ""
echo "开始构建 deb 包..."
dpkg-buildpackage -us -uc -b

echo ""
echo "移动文件到 packages 目录..."
mkdir -p packages
mv ../pastemd-tray_*.deb packages/ 2>/dev/null || true
mv ../pastemd-tray_*.changes packages/ 2>/dev/null || true
mv ../pastemd-tray_*.buildinfo packages/ 2>/dev/null || true

echo ""
echo "✓ 构建完成！"
echo ""
echo "生成的文件："
ls -lh packages/pastemd-tray_*.deb 2>/dev/null || echo "  未找到 deb 文件"

DEB_FILE=$(ls packages/pastemd-tray_*.deb 2>/dev/null | head -1)

echo ""
echo "安装方法："
if [ -n "$DEB_FILE" ]; then
    echo "  sudo dpkg -i $DEB_FILE"
else
    echo "  sudo dpkg -i packages/pastemd-tray_1.0.0_amd64.deb"
fi
echo "  sudo apt-get install -f  # 如果有依赖问题"
echo ""
echo "运行："
echo "  pastemd-tray"
echo "  或从应用菜单启动 'PasteMD Tray'"
echo ""
echo "卸载："
echo "  sudo apt remove pastemd-tray"
