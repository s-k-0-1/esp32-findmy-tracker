"""Draws the app icon (build/icon.ico)."""
import os
from PIL import Image, ImageDraw

S = 1024
img = Image.new("RGBA", (S, S))
d = ImageDraw.Draw(img)
d.rounded_rectangle((32, 32, S - 32, S - 32), 220, fill="#2563eb")
d.ellipse((272, 180, 752, 660), fill="white")
d.polygon([(312, 560), (712, 560), (512, 870)], fill="white")
d.ellipse((400, 308, 624, 532), fill="#2563eb")
os.makedirs("build", exist_ok=True)
img.save("build/icon.ico", sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
