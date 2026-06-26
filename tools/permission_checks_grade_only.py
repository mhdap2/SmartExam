from django.test import Client
from django.contrib.auth import get_user_model
from exams.models import Exam, AnswerSheet
from exams.views import check_exam_access
import os

User = get_user_model()
usernames = ['60010752','62261207','61864207']

out = []
out.append('Grading access checks')
for un in usernames:
    out.append('\n' + '='*40)
    out.append(f'User: {un}')
    user = User.objects.filter(username=un).first()
    if not user:
        out.append('  -> user not found')
        continue
    out.append(f'  role: {getattr(user, "role", "N/A")} is_staff: {user.is_staff}')
    # pick password
    pwd = None
    for p in (un, un+'new'):
        if user.check_password(p):
            pwd = p; break
    out.append(f'  password matched: {pwd is not None}')
    if not pwd:
        continue
    client = Client()
    ok = client.login(username=un, password=pwd)
    out.append(f'  client.login -> {ok}')
    if not ok:
        continue
    # find an exam the user should NOT access
    bad_exam = None
    for e in Exam.objects.all():
        if not check_exam_access(user, e):
            bad_exam = e
            break
    if not bad_exam:
        out.append('  No denying exam found')
        continue
    out.append(f'  Found denying exam: {bad_exam.id} {bad_exam.title}')
    # check grading list
    r = client.get(f'/exams/{bad_exam.id}/grade/', follow=True)
    out.append(f'  GET /exams/{bad_exam.id}/grade/ -> {r.status_code} {getattr(r, "request", {}).get("PATH_INFO", "")}')
    # find an answer sheet
    as_obj = AnswerSheet.objects.filter(exam=bad_exam).first()
    if as_obj:
        r2 = client.get(f'/answersheet/{as_obj.id}/grade/', follow=True)
        out.append(f'  GET /answersheet/{as_obj.id}/grade/ -> {r2.status_code} {getattr(r2, "request", {}).get("PATH_INFO", "")}')
    else:
        out.append('  No answer sheet for this exam to test individual grade URL')

out_path = r'd:\SmartExam\tools\permission_checks_grade_output.txt'
open(out_path, 'w', encoding='utf-8').write('\n'.join(out))
print('Wrote', out_path)
