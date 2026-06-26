# cleanup.py
import os
import shutil
from pathlib import Path

# مسیر روت پروژه
BASE_DIR = Path(__file__).resolve().parent

def clean_project():
    print("--- شروع پاکسازی پروژه ---")
    
    # 1. حذف __pycache__
    for root, dirs, files in os.walk(BASE_DIR):
        if "__pycache__" in dirs:
            path = os.path.join(root, "__pycache__")
            print(f"حذف: {path}")
            shutil.rmtree(path)
            
        # 2. حذف فایل‌های .pyc
        for file in files:
            if file.endswith(".pyc"):
                path = os.path.join(root, file)
                print(f"حذف: {path}")
                os.remove(path)

    print("--- پاکسازی تمام شد. حالا سرور را مجدد اجرا کنید ---")

if __name__ == "__main__":
    clean_project()
