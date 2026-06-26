from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from exams.models import Student, Teacher

User = get_user_model()


class Command(BaseCommand):
    help = 'Create Django User accounts for existing students (username=student_id) and ensure teacher users exist.'

    def handle(self, *args, **options):
        created = []

        # Ensure teachers have linked User accounts
        for t in Teacher.objects.all():
            if t.user:
                # ensure force flag is set so they change password on first login
                t.force_password_change = True
                t.save(update_fields=['force_password_change'])
                self.stdout.write(f'Teacher {t} already has user: {t.user.username}')
                continue
            # create a username from personnel_code if available, else name
            uname = (t.personnel_code or f'{t.first_name}.{t.last_name}').strip()
            u, u_created = User.objects.get_or_create(username=uname)
            pwd = uname
            u.set_password(pwd)
            u.first_name = t.first_name
            u.last_name = t.last_name
            u.role = 'TEACHER'
            u.is_staff = True
            u.save()
            t.user = u
            t.force_password_change = True
            t.save(update_fields=['user', 'force_password_change'])
            created.append(f'Teacher user {uname}/{pwd}')

        # Create standalone User accounts for students (username=student_id)
        for s in Student.objects.all():
            uname = s.student_id
            if not uname:
                continue
            u, u_created = User.objects.get_or_create(username=uname)
            if u_created:
                pwd = uname
                u.set_password(pwd)
                u.first_name = s.first_name
                u.last_name = s.last_name
                u.role = 'STUDENT'
                u.is_staff = False
                u.save()
                created.append(f'Student user {uname}/{pwd}')
            else:
                created.append(f'Student user {uname} already exists')
            # link user to Student record if model has user field
            try:
                s.user = u
                s.force_password_change = True
                s.save(update_fields=['user', 'force_password_change'])
            except Exception:
                # in case migrations not applied yet, skip linking
                pass

        if created:
            self.stdout.write(self.style.SUCCESS('Created/updated accounts:'))
            for c in created:
                self.stdout.write(f' - {c}')
        else:
            self.stdout.write('No accounts were created or updated.')

        self.stdout.write('Note: Students are not linked to Student model by this command (no Student.user field).')
        self.stdout.write('If you want Student objects to be associated with User accounts, consider adding a OneToOneField to Student and running migrations.')
