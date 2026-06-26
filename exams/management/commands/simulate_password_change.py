from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from exams.models import Teacher, Student

User = get_user_model()

class Command(BaseCommand):
    help = 'Simulate a user-initiated password change: set password and clear force_password_change on linked profiles.'

    def add_arguments(self, parser):
        parser.add_argument('--username', required=True, help='Username to change password for')
        parser.add_argument('--new-password', required=True, help='New password to set')

    def handle(self, *args, **options):
        username = options['username']
        new_password = options['new_password']
        u = User.objects.filter(username__iexact=username).first()
        if not u:
            self.stdout.write(f'User {username!r} not found')
            return
        u.set_password(new_password)
        u.save()
        changed = False
        try:
            t = u.teacher_profile
            t.force_password_change = False
            t.save(update_fields=['force_password_change'])
            changed = True
        except Exception:
            pass
        try:
            s = u.student_profile
            s.force_password_change = False
            s.save(update_fields=['force_password_change'])
            changed = True
        except Exception:
            pass
        self.stdout.write(f'Updated password for {u.username!r}. Cleared force flag on linked profiles: {changed}')
