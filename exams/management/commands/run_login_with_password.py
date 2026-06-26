from django.core.management.base import BaseCommand
from django.test import Client

class Command(BaseCommand):
    help = 'Attempt login with given username+password and report access to key pages.'

    def add_arguments(self, parser):
        parser.add_argument('--username', required=True)
        parser.add_argument('--password', required=True)

    def handle(self, *args, **options):
        uname = options['username']
        pwd = options['password']
        urls = [
            ('admin', '/admin/'),
            ('teacher_dashboard', '/teacher/dashboard/'),
            ('student_dashboard', '/student/dashboard/'),
            ('teacher_list', '/teachers/'),
            ('student_list', '/students/'),
            ('exam_list', '/exams/'),
        ]
        client = Client()
        logged_in = client.login(username=uname, password=pwd)
        self.stdout.write(f'login {uname!r} with password {pwd!r} -> {logged_in}')
        for name, url in urls:
            resp = client.get(url, follow=True)
            final_path = resp.request.get('PATH_INFO','')
            status = resp.status_code
            self.stdout.write(f' GET {url} -> status={status} final={final_path}')
