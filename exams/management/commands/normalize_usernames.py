from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from exams.models import Teacher, Student
from django.db import transaction

User = get_user_model()

class Command(BaseCommand):
    help = 'Normalize usernames for Teacher.personnel_code and Student.student_id by removing trailing .0 (if present). Use --apply to perform changes.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true', help='Apply changes instead of dry-run')

    def handle(self, *args, **options):
        apply = options.get('apply', False)
        self.stdout.write('Scanning for values that end with .0...')
        changes = []
        # Teachers
        for t in Teacher.objects.exclude(personnel_code__isnull=True):
            old = str(t.personnel_code).strip()
            if old.endswith('.0'):
                new = old[:-2]
                changes.append(('teacher', t.pk, old, new))
        # Students
        for s in Student.objects.exclude(student_id__isnull=True):
            old = str(s.student_id).strip()
            if old.endswith('.0'):
                new = old[:-2]
                changes.append(('student', s.pk, old, new))

        if not changes:
            self.stdout.write('No entries found that need normalization.')
            return

        self.stdout.write('Found %d candidates:' % len(changes))
        for kind, pk, old, new in changes:
            self.stdout.write(f' - {kind} {pk}: {old} -> {new}')

        if not apply:
            self.stdout.write('\nDry-run mode. No changes applied. Re-run with --apply to perform updates.')
            return

        # apply changes in a transaction
        with transaction.atomic():
            for kind, pk, old, new in changes:
                if kind == 'teacher':
                    t = Teacher.objects.get(pk=pk)
                    # conflict check
                    if User.objects.filter(username=new).exists():
                        self.stdout.write(f'Conflict: username {new} already exists. Skipping teacher {t.pk}.')
                        continue
                    if t.user:
                        u = t.user
                        u.username = new
                        u.set_password(new)
                        u.save()
                    t.personnel_code = new
                    t.force_password_change = True
                    t.save(update_fields=['personnel_code', 'force_password_change'])
                    self.stdout.write(f'Updated teacher {t.pk}: username set to {new}')
                else:
                    s = Student.objects.get(pk=pk)
                    if User.objects.filter(username=new).exists():
                        self.stdout.write(f'Conflict: username {new} already exists. Skipping student {s.pk}.')
                        continue
                    if s.user:
                        u = s.user
                        u.username = new
                        u.set_password(new)
                        u.save()
                    s.student_id = new
                    s.force_password_change = True
                    s.save(update_fields=['student_id', 'force_password_change'])
                    self.stdout.write(f'Updated student {s.pk}: username set to {new}')

        self.stdout.write('\nNormalization complete.')
