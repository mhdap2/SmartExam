from django.test import Client
from django.contrib.auth import get_user_model
from exams.models import Exam
from exams.views import check_exam_access

User = get_user_model()
usernames = ['60010752','62261207','61864207']

print('Starting permission checks...')

for un in usernames:
    print('\n' + '='*60)
    print('User:', un)
    user = User.objects.filter(username=un).first()
    if not user:
        print('  -> user not found')
        continue
    print('  role:', getattr(user, 'role', 'N/A'), 'is_staff:', user.is_staff)

    tried_pwd = None
    for pwd in [un, un + 'new']:
        ok = user.check_password(pwd)
        print(f'  check_password({pwd}):', ok)
        if ok:
            tried_pwd = pwd
            break

    if not tried_pwd:
        print('  No known password matched; skipping client login attempts')
        continue

    client = Client()
    logged_in = client.login(username=un, password=tried_pwd)
    print('  client.login ->', logged_in)
    if not logged_in:
        continue

    # check login redirect
    r = client.get('/login/', follow=True)
    print('  GET /login/ ->', r.status_code, getattr(r, 'request', {}).get('PATH_INFO', ''))

    # admin
    ra = client.get('/admin/', follow=True)
    print('  GET /admin/ ->', ra.status_code, getattr(ra, 'request', {}).get('PATH_INFO', ''))

    # teacher dashboard
    rt = client.get('/teacher/dashboard/', follow=True)
    print('  GET /teacher/dashboard/ ->', rt.status_code, getattr(rt, 'request', {}).get('PATH_INFO', ''))

    # find an exam the user should NOT have access to
    bad_exam = None
    for e in Exam.objects.all():
        if not check_exam_access(user, e):
            bad_exam = e
            break
    if not bad_exam:
        print('  Could not find an exam that denies access for this user (all exams accessible?)')
        continue

    print('  Found exam denying access:', bad_exam.id, bad_exam.title)

    # exam detail
    re = client.get(f'/exams/{bad_exam.id}/', follow=True)
    print('  GET /exams/{}/ ->'.format(bad_exam.id), re.status_code, getattr(re, 'request', {}).get('PATH_INFO', ''))

    # scan
    rs = client.get(f'/exams/{bad_exam.id}/scan/', follow=True)
    print('  GET /exams/{}/scan/ ->'.format(bad_exam.id), rs.status_code, getattr(rs, 'request', {}).get('PATH_INFO', ''))

    # pdf
    rp = client.get(f'/exams/{bad_exam.id}/generate_pdf/', follow=True)
    print('  GET /exams/{}/generate_pdf/ ->'.format(bad_exam.id), rp.status_code, getattr(rp, 'request', {}).get('PATH_INFO', ''))

print('\nPermission checks completed.')
