#!/usr/bin/env python3
"""生成 PasteMD 图标"""

from PIL import Image, ImageDraw

def create_icon(size=256):
    """创建指定尺寸的图标"""
    image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # 渐变蓝色圆形背景
    for i in range(size//2):
        alpha = int(255 * (1 - i/(size//2)))
        color = (74, 144, 217, min(255, alpha + 100))
        draw.ellipse([i, i, size-i, size-i], outline=color)

    # 主圆形
    border_width = max(2, size // 32)
    draw.ellipse([border_width, border_width, size-border_width, size-border_width],
                 fill='#4a90d9', outline='#3a7bc8', width=border_width)

    # 文档矩形
    doc_left = size//4
    doc_top = size//4
    doc_right = size*3//4
    doc_bottom = size*3//4
    radius = max(3, size // 20)

    # 白色文档背景
    draw.rounded_rectangle(
        [doc_left, doc_top, doc_right, doc_bottom],
        radius=radius,
        fill='white',
        outline='#e0e0e0',
        width=max(1, size // 64)
    )

    # 文档内的横线
    line_color = '#4a90d9'
    line_width = max(2, size // 32)
    line_spacing = size // 12
    line_y = doc_top + size // 8

    for _ in range(3):
        draw.line(
            [doc_left + size//16, line_y, doc_right - size//16, line_y],
            fill=line_color,
            width=line_width
        )
        line_y += line_spacing

    # "MD" 标记
    try:
        from PIL import ImageFont
        font_size = max(10, size // 20)
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_size)
        draw.text((doc_left + size//16, doc_bottom - font_size - size//32),
                  "MD", fill='#ff6b35', font=font)
    except:
        # 默认字体
        draw.text((doc_left + size//16, doc_bottom - size//8),
                  "MD", fill='#ff6b35')

    return image

if __name__ == '__main__':
    # 生成多个尺寸
    sizes = [16, 24, 32, 48, 64, 128, 256, 512]

    for size in sizes:
        icon = create_icon(size)
        icon.save(f'pastemd-{size}.png')
        print(f"生成: pastemd-{size}.png")

    # 主图标
    icon_256 = create_icon(256)
    icon_256.save('pastemd.png')
    print("生成: pastemd.png")
