from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from .models import Classroom, Student, Teacher, Subject, Exam, Question, AnswerSheet, AnswerPage, Score
import json

User = get_user_model()

class SimpleCoreTests(TestCase):
    def setUp(self):
        self.cls = Classroom.objects.create(name='Class A')
        self.student = Student.objects.create(first_name='Ali', last_name='Reza', student_id='S100', classroom=self.cls)
        self.user = User.objects.create_user(username='t1', password='pass')
        self.teacher = Teacher.objects.create(user=self.user, first_name='T', last_name='One', personnel_code='P1')
        self.subject = Subject.objects.create(name='Math')
        self.exam = Exam.objects.create(title='Midterm', subject=self.subject)
        self.exam.classrooms.add(self.cls)
        self.exam.grader1 = self.teacher
        self.exam.save()
        self.q1 = Question.objects.create(exam=self.exam, topic='Q1', score=2.0, answer_lines=2)
        self.q2 = Question.objects.create(exam=self.exam, topic='Q2', score=3.0, answer_lines=2)
        self.sheet = AnswerSheet.objects.create(exam=self.exam, student=self.student)

    def test_answerpage_ordering(self):
        p2 = AnswerPage.objects.create(answer_sheet=self.sheet, page_number=2)
        p1 = AnswerPage.objects.create(answer_sheet=self.sheet, page_number=1)
        pages = list(self.sheet.pages.all())
        self.assertEqual([p.page_number for p in pages], [1,2])

    def test_api_grade_save_creates_scores(self):
        c = Client()
        self.assertTrue(c.login(username='t1', password='pass'))
        url = reverse('exams:api_grade_save', args=[self.exam.id, self.student.student_id])
        payload = {'grader_level': 1, 'scores': [{'question_id': self.q1.id, 'value': 1.5}, {'question_id': self.q2.id, 'value': 2.5}]}
        resp = c.post(url, data=json.dumps(payload), content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        s1 = Score.objects.filter(answer_sheet=self.sheet, question=self.q1, grader_level=1).first()
        s2 = Score.objects.filter(answer_sheet=self.sheet, question=self.q2, grader_level=1).first()
        self.assertIsNotNone(s1)
        self.assertIsNotNone(s2)

    def test_generate_pdf_view_returns_pdf(self):
        staff = User.objects.create_user(username='admin', password='admin')
        staff.is_staff = True
        staff.save()
        c = Client()
        c.login(username='admin', password='admin')
        url = reverse('exams:exam_pdf', args=[self.exam.id])
        resp = c.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp['Content-Type'].startswith('application/pdf'))

    def test_reconcile_logs_created_on_reconcile(self):
        # create some scores for graders
        Score.objects.create(answer_sheet=self.sheet, question=self.q1, grader_level=1, value=1.0)
        Score.objects.create(answer_sheet=self.sheet, question=self.q1, grader_level=2, value=1.5)
        # login as staff
        staff = User.objects.create_user(username='admin2', password='admin2')
        staff.is_staff = True
        staff.save()
        c = Client()
        c.login(username='admin2', password='admin2')
        url = reverse('exams:reconcile_sheet', args=[self.sheet.id])
        # post final score for q1
        resp = c.post(url, {f'final_{self.q1.id}': '1.25'})
        self.assertEqual(resp.status_code, 302)  # redirect after save
        # check reconcile log
        from .models import ReconcileLog
        logs = ReconcileLog.objects.filter(answer_sheet=self.sheet, question=self.q1)
        self.assertTrue(logs.exists())

    def test_api_grade_save_forbidden_for_unassigned_teacher(self):
        # create a different teacher who is not assigned to this exam
        user2 = User.objects.create_user(username='t2', password='pass2')
        teacher2 = Teacher.objects.create(user=user2, first_name='T2', last_name='Two', personnel_code='P2')
        c = Client()
        self.assertTrue(c.login(username='t2', password='pass2'))
        url = reverse('exams:api_grade_save', args=[self.exam.id, self.student.student_id])
        payload = {'grader_level': 1, 'scores': [{'question_id': self.q1.id, 'value': 1.0}]}
        resp = c.post(url, data=json.dumps(payload), content_type='application/json')
        # should be forbidden (403)
        self.assertEqual(resp.status_code, 403)
        # ensure no score created for grader_level 1 by this action
        self.assertFalse(Score.objects.filter(answer_sheet=self.sheet, question=self.q1, grader_level=1, value=1.0).exists())

    def test_api_grade_save_allows_superuser(self):
        admin = User.objects.create_superuser(username='super', password='sup')
        c = Client()
        self.assertTrue(c.login(username='super', password='sup'))
        url = reverse('exams:api_grade_save', args=[self.exam.id, self.student.student_id])
        payload = {'grader_level': 1, 'scores': [{'question_id': self.q1.id, 'value': 2.0}]}
        resp = c.post(url, data=json.dumps(payload), content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        s = Score.objects.filter(answer_sheet=self.sheet, question=self.q1, grader_level=1).first()
        self.assertIsNotNone(s)
        self.assertEqual(s.value, 2.0)

    def test_upload_answer_sheet_no_barcode(self):
        # login as teacher
        c = Client()
        self.assertTrue(c.login(username='t1', password='pass'))
        # create a simple in-memory image
        from io import BytesIO
        from PIL import Image as PilImage
        bio = BytesIO()
        img = PilImage.new('RGB', (100,100), color=(73,109,137))
        img.save(bio, 'PNG')
        bio.seek(0)
        url = reverse('exams:upload_answer_sheet', args=[self.exam.id])
        resp = c.post(url, {'file': bio}, format='multipart')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn('status', data)
        self.assertIn(data['status'], ['no_barcode','attached','no_student'])

    def test_upload_answer_sheet_with_barcode(self):
        # monkeypatch zbar_decode to simulate barcode
        import types
        from unittest.mock import patch

        class FakeDecoded:
            def __init__(self, b):
                self.data = b

        def fake_decode(img):
            return [FakeDecoded(b"S100|p=2")]

        c = Client()
        self.assertTrue(c.login(username='t1', password='pass'))
        from io import BytesIO
        from PIL import Image as PilImage
        bio = BytesIO()
        img = PilImage.new('RGB', (100,100), color=(255,255,255))
        img.save(bio, 'PNG')
        bio.seek(0)

        url = reverse('exams:upload_answer_sheet', args=[self.exam.id])
        with patch('exams.views.zbar_decode', fake_decode):
            resp = c.post(url, {'file': bio}, format='multipart')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        # Should attach to student S100 page 2
        self.assertEqual(data.get('student_id'), 'S100')
        self.assertEqual(int(data.get('page', 0)), 2)
        # check AnswerPage created
        pages = list(self.sheet.pages.all())
        self.assertTrue(any(p.page_number == 2 for p in pages))

    def test_upload_answer_sheet_multiple_pages(self):
        # simulate uploading multiple images for the same student with/without page markers
        from unittest.mock import patch
        from io import BytesIO
        from PIL import Image as PilImage

        def fake_decode_1(img):
            class D: pass
            return [type('X', (), {'data': b'S100'})()]

        def fake_decode_2(img):
            class D: pass
            return [type('X', (), {'data': b'S100|p=2'})()]

        def fake_decode_3(img):
            class D: pass
            return [type('X', (), {'data': b'S100:3'})()]

        c = Client()
        self.assertTrue(c.login(username='t1', password='pass'))

        # first upload (no page -> should become page 1)
        bio1 = BytesIO(); PilImage.new('RGB', (50,50)).save(bio1, 'PNG'); bio1.seek(0)
        url = reverse('exams:upload_answer_sheet', args=[self.exam.id])
        with patch('exams.views.zbar_decode', fake_decode_1):
            resp1 = c.post(url, {'file': bio1}, format='multipart')
        self.assertEqual(resp1.status_code, 200)

        # second upload (explicit page 2)
        bio2 = BytesIO(); PilImage.new('RGB', (50,50)).save(bio2, 'PNG'); bio2.seek(0)
        with patch('exams.views.zbar_decode', fake_decode_2):
            resp2 = c.post(url, {'file': bio2}, format='multipart')
        self.assertEqual(resp2.status_code, 200)

        # third upload (explicit page 3)
        bio3 = BytesIO(); PilImage.new('RGB', (50,50)).save(bio3, 'PNG'); bio3.seek(0)
        with patch('exams.views.zbar_decode', fake_decode_3):
            resp3 = c.post(url, {'file': bio3}, format='multipart')
        self.assertEqual(resp3.status_code, 200)

        pages = list(self.sheet.pages.all())
        numbers = sorted([p.page_number for p in pages])
        self.assertTrue(1 in numbers and 2 in numbers and 3 in numbers)

    def test_generate_pdf_many_questions(self):
        # ensure PDF generation works for exams with many questions
        staff = User.objects.create_user(username='staff2', password='s2')
        staff.is_staff = True
        staff.save()
        # create many questions
        for i in range(30):
            Question.objects.create(exam=self.exam, topic=f'Q{i}', score=1.0, answer_lines=1)
        c = Client()
        c.login(username='staff2', password='s2')
        url = reverse('exams:exam_pdf', args=[self.exam.id])
        resp = c.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp['Content-Type'].startswith('application/pdf'))
