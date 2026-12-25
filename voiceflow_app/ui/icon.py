"""Application, taskbar and tray artwork."""

from PIL import Image, ImageDraw


def app_icon():
    image = Image.new("RGBA", (64, 64))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, 63, 63), radius=15, fill="#112638")
    for i, h in enumerate((7, 14, 22, 14, 7)):
        x = 14 + i * 9
        draw.line((x + 3, 32 - h, x - 3, 32 + h), fill="#4ce9c6" if i < 3 else "#76c4ff", width=6)
    return image
