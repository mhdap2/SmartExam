from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from exams.models import Teacher, Student

User = get_user_model()

class Command(BaseCommand):
    help = 'Inspect User/Teacher/Student by username, personnel code, or student_id'

    def add_arguments(self, parser):
        parser.add_argument('--username', help='Username to look for')
        parser.add_argument('--personnel', help='Teacher personnel_code to look for')
        parser.add_argument('--studentid', help='Student student_id to look for')

    def handle(self, *args, **options):
        username = options.get('username')
        personnel = options.get('personnel')
        studentid = options.get('studentid')

        if username:
            users = User.objects.filter(username__iexact=username)
            if not users.exists():
                self.stdout.write(f'No User with username exactly "{username}" (case-insensitive)')
            for u in users:
                self.stdout.write(f'User: id={u.pk} username={u.username!r} is_active={u.is_active} is_staff={u.is_staff} is_superuser={u.is_superuser} role={getattr(u, "role", None)} first_name={u.first_name} last_name={u.last_name}')
                # linked teacher/student
                try:
                    t = u.teacher_profile
                    self.stdout.write(f'  linked Teacher id={t.pk} personnel_code={t.personnel_code!r} force_password_change={t.force_password_change}')
                except Exception:
                    pass
                try:
                    s = u.student_profile
                    self.stdout.write(f'  linked Student id={s.pk} student_id={s.student_id!r} force_password_change={s.force_password_change}')
                except Exception:
                    pass

        if personnel:
            ts = Teacher.objects.filter(personnel_code__iexact=personnel)
            if not ts.exists():
                self.stdout.write(f'No Teacher with personnel_code exactly "{personnel}"')
            for t in ts:
                self.stdout.write(f'Teacher: id={t.pk} name={t.first_name} {t.last_name} personnel_code={t.personnel_code!r} user_id={getattr(t.user, "pk", None)} username={getattr(t.user, "username", None)!r} force_password_change={t.force_password_change}')

        if studentid:
            ss = Student.objects.filter(student_id__iexact=studentid)
            if not ss.exists():
                self.stdout.write(f'No Student with student_id exactly "{studentid}"')
            for s in ss:
                self.stdout.write(f'Student: id={s.pk} name={s.first_name} {s.last_name} student_id={s.student_id!r} user_id={getattr(s.user, "pk", None)} username={getattr(s.user, "username", None)!r} force_password_change={s.force_password_change}')
