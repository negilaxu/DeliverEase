from PIL import Image
import os

def optimize_images(directory):
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.lower().endswith(('.png', '.jpg', '.jpeg')):
                filepath = os.path.join(root, file)
                try:
                    img = Image.open(filepath)
                    img.save(filepath, optimize=True, quality=85)
                except Exception as e:
                    print(f"Error optimizing {filepath}: {e}")

optimize_images('./core/static/images/')
