import pytest
from django.conf import settings
from django.test import Client

@pytest.fixture
def client():
    return Client()

@pytest.fixture
def django_db_setup():
    settings.DATABASES['default'] = {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }