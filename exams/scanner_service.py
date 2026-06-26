import os
import sys
from pathlib import Path
import cv2
import numpy as np

# --- اعمال پچ DLL برای محیط جنگو ---
if sys.platform == 'win32':
    try:
        # فرض بر این است که فایل در exams/scanner_service.py است
        # پس باید دو مرحله به عقب برگردیم تا به ریشه پروژه برسیم و سپس به venv برویم
        base_dir = Path(__file__).resolve().parent.parent
        pyzbar_dir = base_dir / 'venv' / 'Lib' / 'site-packages' / 'pyzbar'
        
        if pyzbar_dir.exists():
            os.add_dll_directory(str(pyzbar_dir))
            
            # لود دستی برای اطمینان مضاعف
            import ctypes
            ctypes.CDLL(str(pyzbar_dir / 'libiconv.dll'))
            ctypes.CDLL(str(pyzbar_dir / 'libzbar-64.dll'))
    except Exception as e:
        print(f"Scanner Warning: {e}")

from pyzbar.pyzbar import decode

def extract_barcode_data(image_stream):
    """
    تصویر را از حافظه می‌خواند و بارکد آن را استخراج می‌کند.
    """
    try:
        # ۱. تبدیل فایل آپلود شده به فرمت قابل خواندن توسط OpenCV
        # خواندن بایت‌ها از استریم
        file_bytes = np.asarray(bytearray(image_stream.read()), dtype=np.uint8)
        
        # دیکد کردن بایت‌ها به تصویر
        img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
        
        if img is None:
            return {"success": False, "error": "فایل ارسال شده تصویر معتبر نیست."}

        # ۲. اسکن بارکد
        decoded_objects = decode(img)
        
        if not decoded_objects:
            return {"success": False, "error": "هیچ بارکدی در تصویر یافت نشد."}
            
        # ۳. استخراج اطلاعات (اولین بارکد پیدا شده)
        obj = decoded_objects[0]
        barcode_data = obj.data.decode("utf-8") # تبدیل بایت به استرینگ
        
        return {
            "success": True,
            "data": barcode_data,
            "type": obj.type
        }

    except Exception as e:
        return {"success": False, "error": str(e)}
