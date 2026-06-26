import os
import sys
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
font_path = os.path.join(ROOT, 'Vazir.ttf')
urls = [
    'https://github.com/rastikerdar/vazir-font/raw/master/Vazir.ttf',
    'https://github.com/rastikerdar/vazir/raw/master/Vazir.ttf',
    'https://raw.githubusercontent.com/rastikerdar/vazir-font/master/Vazir.ttf',
    'https://raw.githubusercontent.com/rastikerdar/vazir/master/Vazir.ttf',
]

if os.path.exists(font_path):
    print('Vazir.ttf already exists at', font_path)
    sys.exit(0)

print('Attempting to download Vazir.ttf to', font_path)
for url in urls:
    try:
        print('Trying', url)
        urllib.request.urlretrieve(url, font_path)
        print('Downloaded successfully from', url)
        sys.exit(0)
    except Exception as e:
        print('Failed:', e)

print('All download attempts failed. Please download Vazir.ttf manually and place it in the project root:', font_path)
sys.exit(1)
