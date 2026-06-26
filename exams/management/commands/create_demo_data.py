from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from exams.models import Classroom, Student, Teacher, Subject, Exam, Question

User = get_user_model()


class Command(BaseCommand):
    help = 'Create demo users, classrooms, students, subject, and an exam for quick local testing.'

    def handle(self, *args, **options):
        created = []
        # Superuser / admin
        admin_username = 'admin'
        admin_password = 'admin'
        admin, a_created = User.objects.get_or_create(username=admin_username)
        if a_created:
            admin.set_password(admin_password)
            admin.is_staff = True
            admin.is_superuser = True
            admin.save()
            created.append(f'superuser {admin_username}')

        # Create classrooms
        cls_a, _ = Classroom.objects.get_or_create(name='Class A')
        cls_b, _ = Classroom.objects.get_or_create(name='Class B')
        created += ['Class A', 'Class B']

        # Create students
        for i in range(1, 6):
            sid = f'S{i:03d}'
            Student.objects.get_or_create(student_id=sid, defaults={'first_name': f'St{i}', 'last_name': 'Demo', 'classroom': cls_a})
        for i in range(6, 11):
            sid = f'S{i:03d}'
            Student.objects.get_or_create(student_id=sid, defaults={'first_name': f'St{i}', 'last_name': 'Demo', 'classroom': cls_b})
        created.append('10 students')

        # Create teachers
        tuser1, _ = User.objects.get_or_create(username='t1')
        tuser1.set_password('pass')
        tuser1.save()
        teacher1, _ = Teacher.objects.get_or_create(user=tuser1, defaults={'first_name': 'Teacher', 'last_name': 'One', 'personnel_code': 'T1'})

        tuser2, _ = User.objects.get_or_create(username='t2')
        tuser2.set_password('pass2')
        tuser2.save()
        teacher2, _ = Teacher.objects.get_or_create(user=tuser2, defaults={'first_name': 'Teacher', 'last_name': 'Two', 'personnel_code': 'T2'})

        created += ['2 teachers']

        # Subject and exam
        subject, _ = Subject.objects.get_or_create(name='Mathematics', defaults={'teacher': teacher1})
        exam, _ = Exam.objects.get_or_create(title='Demo Exam', subject=subject)
        exam.classrooms.add(cls_a, cls_b)
        exam.grader1 = teacher1
        exam.grader2 = teacher2
        exam.save()

        # Questions
        Question.objects.filter(exam=exam).delete()
        for i in range(1, 6):
            Question.objects.create(exam=exam, topic=f'Q{i}', score=1.0, answer_lines=2)

        created.append('demo exam with questions')

        self.stdout.write(self.style.SUCCESS('Demo data created (or already existed).'))
        self.stdout.write('Credentials: admin/admin (superuser), t1/pass (teacher1), t2/pass2 (teacher2)')
