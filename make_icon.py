from PIL import Image, ImageDraw

S = 512
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.ellipse((40, 90, 472, 500), fill=(255, 107, 107, 255))
d.ellipse((90, 130, 260, 260), fill=(255, 150, 150, 120))
d.polygon([(256, 110), (200, 40), (256, 70), (312, 40)], fill=(78, 205, 120, 255))
d.rectangle((246, 50, 266, 120), fill=(60, 160, 90, 255))
img.save("icon.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
