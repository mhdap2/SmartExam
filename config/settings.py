import os
from pathlib import Path
import importlib.util

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-secure-rewrite-key'
DEBUG = False
ALLOWED_HOSTS = ['*']

# بررسی وجود بسته corsheaders
_CORS_AVAILABLE = importlib.util.find_spec("corsheaders") is not None

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Third party
    'rest_framework',
    'rest_framework.authtoken',
    # My App
    'core',
    'exams',
]

# فقط در صورت نصب بودن، corsheaders را اضافه کن
if _CORS_AVAILABLE and 'corsheaders' not in INSTALLED_APPS:
    INSTALLED_APPS.insert(0, 'corsheaders')

MIDDLEWARE = [
    'config.middleware.BlockNamedPathsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'exams.middleware.ForcePasswordChangeMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# فقط در صورت نصب بودن، CorsMiddleware را نزدیک ابتدای میدل‌ویر اضافه کن
if _CORS_AVAILABLE and 'corsheaders.middleware.CorsMiddleware' not in MIDDLEWARE:
    MIDDLEWARE.insert(0, 'corsheaders.middleware.CorsMiddleware')

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                # اضافه کردن context processor سفارشی
                'core.context_processors.user_role',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# مدل کاربر جدید را معرفی می‌کنیم
AUTH_USER_MODEL = 'core.User'

LANGUAGE_CODE = 'fa-ir'
TIME_ZONE = 'Asia/Tehran'
USE_I18N = True
USE_TZ = True

MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# Static Files
STATIC_URL = '/static/'
STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]
STATIC_ROOT = BASE_DIR / 'staticfiles'

# تنظیمات دسترسی فرانت‌اند
if _CORS_AVAILABLE:
    CORS_ALLOW_ALL_ORIGINS = True
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# هدایت کاربر لاگین‌نکرده به صفحه ورود
LOGIN_URL = '/login/'

# بعد از اینکه لاگین کرد، خودکار برود به داشبورد
LOGIN_REDIRECT_URL = '/dashboard/'

# بعد از خروج، به صفحه ورود برود (تنظیم یکنواخت)
LOGOUT_REDIRECT_URL = '/login/'