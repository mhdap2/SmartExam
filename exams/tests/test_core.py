from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from exams.models import Classroom, Student, Teacher, Subject, Exam, Question, AnswerSheet, AnswerPage, Score
import io

User = get_user_model()

class CoreTests(TestCase):
    def setUp(self):
        # create classroom and student
        self.cls = Classroom.objects.create(name='Class A')
        self.student = Student.objects.create(first_name='Ali', last_name='Reza', student_id='S100', classroom=self.cls)

        # create teacher and user
        self.user = User.objects.create_user(username='t1', password='pass')
        self.teacher = Teacher.objects.create(user=self.user, first_name='T', last_name='One', personnel_code='P1')

        # subject and exam
        self.subject = Subject.objects.create(name='Math')
        self.exam = Exam.objects.create(title='Midterm', subject=self.subject)
        self.exam.classrooms.add(self.cls)

        # assign grader1
        self.exam.grader1 = self.teacher
        self.exam.save()

        # create a question
        self.q1 = Question.objects.create(exam=self.exam, topic='Q1', score=2.0, answer_lines=2)
        self.q2 = Question.objects.create(exam=self.exam, topic='Q2', score=3.0, answer_lines=2)

        # create answer sheet
        self.sheet = AnswerSheet.objects.create(exam=self.exam, student=self.student)

    def test_answerpage_ordering(self):
        # create pages out of order
        p2 = AnswerPage.objects.create(answer_sheet=self.sheet, page_number=2)
        p1 = AnswerPage.objects.create(answer_sheet=self.sheet, page_number=1)
        pages = list(self.sheet.pages.all())
        self.assertEqual([p.page_number for p in pages], [1,2])

    def test_api_grade_save_creates_scores(self):
        c = Client()
        logged = c.login(username='t1', password='pass')
        self.assertTrue(logged)
        url = reverse('exams:api_grade_save', args=[self.exam.id, self.student.student_id])
        payload = {
            'grader_level': 1,
            'scores': [
                {'question_id': self.q1.id, 'value': 1.5},
                {'question_id': self.q2.id, 'value': 2.5},
            ]
        }
        import json
        resp = c.post(url, data=json.dumps(payload), content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        # check scores exist
        s1 = Score.objects.filter(answer_sheet=self.sheet, question=self.q1, grader_level=1).first()
        s2 = Score.objects.filter(answer_sheet=self.sheet, question=self.q2, grader_level=1).first()
        self.assertIsNotNone(s1)
        self.assertIsNotNone(s2)
        self.assertAlmostEqual(s1.value, 1.5)
        self.assertAlmostEqual(s2.value, 2.5)

    def test_generate_pdf_view_returns_pdf(self):
        # make a staff user
        staff = User.objects.create_user(username='admin', password='admin')
        staff.is_staff = True
        staff.save()
        c = Client()
        c.login(username='admin', password='admin')
        url = reverse('exams:exam_pdf', args=[self.exam.id])
        resp = c.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp['Content-Type'].startswith('application/pdf'))
