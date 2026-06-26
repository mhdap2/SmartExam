import os
import django
from django.test import Client

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

c = Client()

def try_login(username, password):
    print('---')
    print('Trying login:', username)
    resp = c.post('/login/', {'username': username, 'password': password}, follow=True)
    print('Status code after login:', resp.status_code)
    print('Final path:', resp.request.get('PATH_INFO'))
    if resp.redirect_chain:
        print('Redirect chain:')
        for r in resp.redirect_chain:
            print(' ', r)
    # try password change page access
    resp2 = c.get('/password/change/', follow=True)
    print('Password change page status:', resp2.status_code, 'path:', resp2.request.get('PATH_INFO'))
    return resp, resp2

# Candidates from demo
accounts = [
    ('admin', 'admin'),
    ('t1', 'pass'),
    ('t2', 'pass2'),
]

# also attempt students found in DB (S001..S010)
for a in accounts:
    try_login(*a)

# try a few students
for i in range(1, 6):
    uname = f'S{i:03d}'
    try_login(uname, uname)

print('Done')
