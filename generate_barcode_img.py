import barcode
from barcode.writer import ImageWriter

# شناسه دانش‌آموز (طبق PDF شما: 403001)
student_id = "403001"

# تولید بارکد استاندارد
EAN = barcode.get_barcode_class('code128')
ean = EAN(student_id, writer=ImageWriter())

# ذخیره عکس
filename = ean.save('test_scan')
print(f"✅ فایل تصویر {filename} ساخته شد.")
