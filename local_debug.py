from PIL import Image
from pyzbar.pyzbar import decode

try:
    img = Image.open("test_scan.png")
    decoded = decode(img)
    print(f"Image Size: {img.size}")
    if decoded:
        print(f"✅ Success! Data: {decoded[0].data.decode('utf-8')}")
    else:
        print("❌ Failed to read barcode locally.")
except Exception as e:
    print(f"❌ Error: {e}")
    