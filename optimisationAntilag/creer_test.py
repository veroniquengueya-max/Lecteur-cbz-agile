import io
import zipfile
from PIL import Image, ImageDraw

with zipfile.ZipFile("test.cbz", "w") as archive:
    for i in range(1, 11):
        image = Image.effect_noise((2000, 3000), 60).convert("RGB")
        ImageDraw.Draw(image).text((800, 1200), str(i), fill="red", font_size=600)
        tampon = io.BytesIO()
        image.save(tampon, "JPEG")
        archive.writestr(f"page{i}.jpg", tampon.getvalue())

print("test.cbz créé")