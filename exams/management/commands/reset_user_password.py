from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from exams.models import Teacher, Student

User = get_user_model()

class Command(BaseCommand):
    help = 'Reset password for a user by username or personnel code. Use --force to set force_password_change on linked profile.'

    def add_arguments(self, parser):
        parser.add_argument('--username', help='Username to reset')
        parser.add_argument('--personnel', help='Teacher personnel_code to reset')
        parser.add_argument('--password', help='New password to set', required=True)
        parser.add_argument('--force', action='store_true', help='Set force_password_change on linked profiles')

    def handle(self, *args, **options):
        username = options.get('username')
        personnel = options.get('personnel')
        password = options.get('password')
        force_flag = options.get('force', False)

        if not username and not personnel:
            self.stdout.write('Provide --username or --personnel')
            return

        targets = []
        if username:
            targets = list(User.objects.filter(username__iexact=username))
            if not targets:
                self.stdout.write(f'No User found with username "{username}"')
                return
        else:
            t = Teacher.objects.filter(personnel_code__iexact=personnel).first()
            if not t:
                self.stdout.write(f'No Teacher found with personnel_code "{personnel}"')
                return
            if not t.user:
                self.stdout.write(f'Teacher {t.pk} has no linked User')
                return
            targets = [t.user]

        for u in targets:
            u.set_password(password)
            u.save()
            # set force flag on linked profiles if requested or always
            try:
                tp = u.teacher_profile
                tp.force_password_change = True if force_flag or True else False
                tp.save(update_fields=['force_password_change'])
            except Exception:
                pass
            try:
                sp = u.student_profile
                sp.force_password_change = True if force_flag or True else False
                sp.save(update_fields=['force_password_change'])
            except Exception:
                pass
            self.stdout.write(f'Set password for user {u.username!r} (id={u.pk}). force_password_change set on linked profiles.')
