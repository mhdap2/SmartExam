from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from exams.models import Teacher, Student
from django.db import transaction

User = get_user_model()

class Command(BaseCommand):
    help = 'Ensure Users linked to Teacher/Student have correct role and is_staff flags. Use --apply to change.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true', help='Apply changes')

    def handle(self, *args, **options):
        apply = options.get('apply', False)
        to_change = []
        for t in Teacher.objects.exclude(user__isnull=True):
            u = t.user
            expected_role = 'TEACHER'
            expected_staff = True
            if getattr(u, 'role', None) != expected_role or u.is_staff != expected_staff:
                to_change.append(('teacher', t.pk, u.pk, u.username, u.role, u.is_staff))
        for s in Student.objects.exclude(user__isnull=True):
            u = s.user
            expected_role = 'STUDENT'
            expected_staff = False
            if getattr(u, 'role', None) != expected_role or u.is_staff != expected_staff:
                to_change.append(('student', s.pk, u.pk, u.username, u.role, u.is_staff))

        if not to_change:
            self.stdout.write('No inconsistencies found.')
            return
        self.stdout.write(f'Found {len(to_change)} inconsistent user(s):')
        for kind, obj_pk, u_pk, uname, role, is_staff in to_change:
            self.stdout.write(f' - {kind} {obj_pk} -> user {u_pk} ({uname!r}): role={role} is_staff={is_staff}')

        if not apply:
            self.stdout.write('\nDry-run. Re-run with --apply to fix these users.')
            return

        with transaction.atomic():
            for kind, obj_pk, u_pk, uname, role, is_staff in to_change:
                u = User.objects.get(pk=u_pk)
                if kind == 'teacher':
                    u.role = 'TEACHER'
                    u.is_staff = True
                else:
                    u.role = 'STUDENT'
                    u.is_staff = False
                u.save()
                self.stdout.write(f'Updated user {u_pk} ({u.username!r}) -> role={u.role} is_staff={u.is_staff}')
        self.stdout.write('\nDone.')
