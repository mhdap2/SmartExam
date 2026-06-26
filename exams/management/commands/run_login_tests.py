from django.core.management.base import BaseCommand
from django.test import Client
from django.contrib.auth import get_user_model, authenticate

User = get_user_model()

class Command(BaseCommand):
    help = 'Login-test given usernames and check access to key pages.'

    def add_arguments(self, parser):
        parser.add_argument('--usernames', nargs='+', help='List of usernames to test', required=False)

    def handle(self, *args, **options):
        usernames = options.get('usernames') or ['60010752','62261207','61864207']
        urls = [
            ('admin', '/admin/'),
            ('teacher_dashboard', '/teacher/dashboard/'),
            ('student_dashboard', '/student/dashboard/'),
            ('teacher_list', '/teachers/'),
            ('student_list', '/students/'),
            ('exam_list', '/exams/'),
        ]

        results = {}
        for uname in usernames:
            results[uname] = {'login': False, 'responses': {}}
            try:
                u = User.objects.filter(username__iexact=uname).first()
                if not u:
                    self.stdout.write(f'User {uname!r} not found')
                    continue
            except Exception as e:
                self.stdout.write(f'Error finding user {uname}: {e}')
                continue

            client = Client()
            # attempt login
            logged_in = client.login(username=uname, password=uname)
            # also try authenticate() directly
            auth_user = authenticate(username=uname, password=uname)
            self.stdout.write(f'[{uname}] authenticate() returned: {bool(auth_user)}')
            results[uname]['login'] = logged_in
            self.stdout.write(f'[{uname}] login success: {logged_in}')
            for name, url in urls:
                try:
                    resp = client.get(url, follow=True)
                    final_path = resp.request.get('PATH_INFO', '')
                    status = resp.status_code
                    # find if redirected to login
                    redirected_to_login = False
                    if 'login' in final_path or final_path.startswith('/admin/login') or final_path.startswith('/admin/') and status in (301,302):
                        redirected_to_login = True
                    results[uname]['responses'][name] = (status, final_path)
                    self.stdout.write(f'  GET {url} -> status={status} final_path={final_path}')
                except Exception as e:
                    self.stdout.write(f'  GET {url} -> ERROR: {e}')

        self.stdout.write('\nSummary:')
        for uname, data in results.items():
            self.stdout.write(f'User {uname}: login={data["login"]}')
            for name, info in data['responses'].items():
                self.stdout.write(f'  {name}: {info}')
