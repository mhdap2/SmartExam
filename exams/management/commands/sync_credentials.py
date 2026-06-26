from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from exams.models import Teacher, Student
from django.db import transaction

User = get_user_model()

class Command(BaseCommand):
    help = 'Ensure teacher/student usernames and passwords match personnel_code/student_id, set roles, disable admin access (is_staff=False). Use --apply to perform changes.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true', help='Apply changes instead of dry-run')

    def handle(self, *args, **options):
        apply = options.get('apply', False)
        actions = []
        # Teachers
        for t in Teacher.objects.all():
            code = (t.personnel_code or '').strip()
            if not code:
                actions.append((t, 'missing_personnel_code', None))
                continue
            actions.append((t, 'ensure_user', code))
        # Students
        for s in Student.objects.all():
            sid = (s.student_id or '').strip()
            if not sid:
                actions.append((s, 'missing_student_id', None))
                continue
            actions.append((s, 'ensure_user', sid))

        if not apply:
            self.stdout.write('Dry-run: The following actions would be performed:')
            for obj, action, code in actions:
                if action == 'missing_personnel_code':
                    self.stdout.write(f' - Teacher id={obj.pk} {obj.first_name} {obj.last_name}: no personnel_code')
                elif action == 'missing_student_id':
                    self.stdout.write(f' - Student id={obj.pk} {obj.first_name} {obj.last_name}: no student_id')
                else:
                    kind = 'Teacher' if isinstance(obj, Teacher) else 'Student'
                    self.stdout.write(f' - {kind} id={obj.pk} will use credentials username={code} password={code}')
            self.stdout.write('\nRe-run with --apply to apply changes.')
            return

        with transaction.atomic():
            for obj, action, code in actions:
                if action == 'missing_personnel_code' or action == 'missing_student_id':
                    self.stdout.write(f'Skipping {obj}: missing identifier')
                    continue
                # Ensure username not conflicting
                existing = User.objects.filter(username=code).exclude(pk=getattr(obj.user, 'pk', None) if hasattr(obj, 'user') and obj.user else None)
                if existing.exists():
                    self.stdout.write(f'Conflict: username {code} exists and not linked to this profile. Skipping {obj}.')
                    continue
                # get or create user
                if hasattr(obj, 'user') and obj.user:
                    u = obj.user
                else:
                    u, created = User.objects.get_or_create(username=code)
                # set username to code (ensure normalized)
                u.username = code
                # set password to code
                u.set_password(code)
                # set role
                if isinstance(obj, Teacher):
                    u.role = 'TEACHER'
                    u.is_staff = False
                else:
                    u.role = 'STUDENT'
                    u.is_staff = False
                u.is_active = True
                u.save()
                # link back
                if isinstance(obj, Teacher):
                    obj.user = u
                    obj.force_password_change = True
                    obj.save(update_fields=['user', 'force_password_change'])
                else:
                    obj.user = u
                    obj.force_password_change = True
                    obj.save(update_fields=['user', 'force_password_change'])
                self.stdout.write(f'Updated {type(obj).__name__} id={obj.pk}: username/password set to {code}, role={u.role}, is_staff={u.is_staff}')

        self.stdout.write('Done.')
