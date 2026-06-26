from barcode import Code128
from barcode.writer import ImageWriter
from PIL import Image

# 1. تولید بارکد خام
student_id = "403001" 
writer = ImageWriter()
# تنظیمات برای خوانایی بهتر (ضخامت و ارتفاع)
options = {
    'module_width': 0.4, 
    'module_height': 15.0, 
    'quiet_zone': 10.0,
    'font_size': 10,
    'text_distance': 5.0,
    'background': 'white', # درخواست پس‌زمینه سفید
    'foreground': 'black'
}

my_code = Code128(student_id, writer=writer)
filename = my_code.save("temp_barcode", options=options)

# 2. اطمینان صد در صد از سفید بودن پس زمینه (Fix Transparency Issue)
img = Image.open(f"{filename}")
# ساخت یک تصویر سفید خالص هم اندازه بارکد
background = Image.new("RGB", img.size, (255, 255, 255))
# چسباندن بارکد روی پس زمینه سفید (استفاده از کانال آلفا به عنوان ماسک اگر وجود داشته باشد)
if img.mode == 'RGBA':
    background.paste(img, mask=img.split()[3])
else:
    background.paste(img)

# ذخیره نهایی
background.save("test_scan.png")
print("✅ Barcode saved as test_scan.png (With White Background)")
