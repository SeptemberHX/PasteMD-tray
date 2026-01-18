#!/usr/bin/env python3
"""
调查 Linux 剪贴板所有可用格式
在 WPS 中复制公式后运行此脚本
"""

import subprocess
import os

def main():
    print("=" * 60)
    print("Linux 剪贴板格式调查")
    print("=" * 60)
    print("\n请先在 WPS 中复制一个公式，然后按 Enter...")
    input()

    # 获取所有可用的 targets
    print("\n1. 获取剪贴板支持的所有格式 (TARGETS)...")
    result = subprocess.run(
        ['xclip', '-selection', 'clipboard', '-t', 'TARGETS', '-o'],
        capture_output=True
    )

    if result.returncode != 0:
        print("错误：无法读取剪贴板")
        return

    targets = result.stdout.decode('utf-8', errors='ignore').strip().split('\n')
    print(f"找到 {len(targets)} 种格式：")
    for t in targets:
        print(f"  - {t}")

    # 保存每种格式的内容
    output_dir = "/tmp/wps_clipboard"
    os.makedirs(output_dir, exist_ok=True)

    print(f"\n2. 读取每种格式的内容，保存到 {output_dir}/")

    for target in targets:
        target = target.strip()
        if not target:
            continue

        try:
            result = subprocess.run(
                ['xclip', '-selection', 'clipboard', '-t', target, '-o'],
                capture_output=True,
                timeout=5
            )

            if result.returncode == 0 and result.stdout:
                safe_name = target.replace('/', '_')
                filepath = os.path.join(output_dir, safe_name)

                with open(filepath, 'wb') as f:
                    f.write(result.stdout)

                size = len(result.stdout)
                preview = ""

                # 尝试文本预览
                try:
                    text = result.stdout.decode('utf-8', errors='ignore')[:200]
                    if text.strip():
                        preview = text.replace('\n', '\\n')[:80]
                except:
                    pass

                # 检查是否包含公式相关标记
                marker = ""
                if b'<m:' in result.stdout or b'oMath' in result.stdout or b'<math' in result.stdout:
                    marker = " *** 含公式标记! ***"

                print(f"\n  [{target}] {size} bytes{marker}")
                if preview:
                    print(f"    预览: {preview}")

        except Exception as e:
            print(f"  [{target}] 读取失败: {e}")

    print(f"\n3. 所有数据已保存到: {output_dir}/")
    print("\n检查是否有公式相关格式...")

    # 列出保存的文件
    for f in os.listdir(output_dir):
        filepath = os.path.join(output_dir, f)
        with open(filepath, 'rb') as file:
            content = file.read()
            if b'<m:' in content or b'oMath' in content or b'<math' in content or b'equation' in content.lower():
                print(f"  ★ {f} 包含公式相关内容!")

if __name__ == '__main__':
    main()
