from django.test import Client
from django.contrib.auth import get_user_model
from exams.models import Exam
from exams.views import check_exam_access

User = get_user_model()
usernames = ['60010752','62261207','61864207']

out_lines = []
out_lines.append('Starting permission checks...')

for un in usernames:
    out_lines.append('\n' + '='*60)
    out_lines.append('User: %s' % un)
    user = User.objects.filter(username=un).first()
    if not user:
        out_lines.append('  -> user not found')
        continue
    out_lines.append('  role: %s is_staff: %s' % (getattr(user, 'role', 'N/A'), user.is_staff))

    tried_pwd = None
    for pwd in [un, un + 'new']:
        ok = user.check_password(pwd)
        out_lines.append('  check_password(%s): %s' % (pwd, ok))
        if ok:
            tried_pwd = pwd
            break

    if not tried_pwd:
        out_lines.append('  No known password matched; skipping client login attempts')
        continue

    client = Client()
    logged_in = client.login(username=un, password=tried_pwd)
    out_lines.append('  client.login -> %s' % logged_in)
    if not logged_in:
        continue

    r = client.get('/login/', follow=True)
    out_lines.append('  GET /login/ -> %s %s' % (r.status_code, getattr(r, 'request', {}).get('PATH_INFO', '')))

    ra = client.get('/admin/', follow=True)
    out_lines.append('  GET /admin/ -> %s %s' % (ra.status_code, getattr(ra, 'request', {}).get('PATH_INFO', '')))

    rt = client.get('/teacher/dashboard/', follow=True)
    out_lines.append('  GET /teacher/dashboard/ -> %s %s' % (rt.status_code, getattr(rt, 'request', {}).get('PATH_INFO', '')))

    bad_exam = None
    for e in Exam.objects.all():
        if not check_exam_access(user, e):
            bad_exam = e
            break
    if not bad_exam:
        out_lines.append('  Could not find an exam that denies access for this user (all exams accessible?)')
        continue

    out_lines.append('  Found exam denying access: %s %s' % (bad_exam.id, bad_exam.title))

    re = client.get(f'/exams/{bad_exam.id}/', follow=True)
    out_lines.append('  GET /exams/%s/ -> %s %s' % (bad_exam.id, re.status_code, getattr(re, 'request', {}).get('PATH_INFO', '')))

    rs = client.get(f'/exams/{bad_exam.id}/scan/', follow=True)
    out_lines.append('  GET /exams/%s/scan/ -> %s %s' % (bad_exam.id, rs.status_code, getattr(rs, 'request', {}).get('PATH_INFO', '')))

    rp = client.get(f'/exams/{bad_exam.id}/generate_pdf/', follow=True)
    out_lines.append('  GET /exams/%s/generate_pdf/ -> %s %s' % (bad_exam.id, rp.status_code, getattr(rp, 'request', {}).get('PATH_INFO', '')))
    # grading list page
    rg = client.get(f'/exams/{bad_exam.id}/grade/', follow=True)
    out_lines.append('  GET /exams/%s/grade/ -> %s %s' % (bad_exam.id, rg.status_code, getattr(rg, 'request', {}).get('PATH_INFO', '')))

    # try a specific answer sheet for this exam (if any)
    as_obj = None
    try:
        as_obj = bad_exam.answersheet_set.first()
    except Exception:
        as_obj = None
    if as_obj:
        ra = client.get(f'/answersheet/{as_obj.id}/grade/', follow=True)
        out_lines.append('  GET /answersheet/%s/grade/ -> %s %s' % (as_obj.id, ra.status_code, getattr(ra, 'request', {}).get('PATH_INFO', '')))
    else:
        out_lines.append('  No answer sheet found for exam %s to test individual grading URL.' % bad_exam.id)

out_lines.append('\nPermission checks completed.')

out_path = r'd:\SmartExam\tools\permission_checks_output.txt'
open(out_path,'w',encoding='utf-8').write('\n'.join(out_lines))
print(f'Wrote {out_path}')
