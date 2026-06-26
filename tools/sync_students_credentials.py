import os,sys
sys.path.insert(0, r'd:\SmartExam')
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.contrib.auth import get_user_model
from exams.models import Student

User = get_user_model()

print('Starting student credential sync...')
updated = 0
skipped = []
for s in Student.objects.all():
    sid = str(s.student_id).strip() if s.student_id else None
    if not sid:
        skipped.append((s.pk, 'no student_id'))
        continue
    if hasattr(s, 'user') and s.user:
        u = s.user
        if u.username != sid:
            if User.objects.filter(username=sid).exclude(pk=u.pk).exists():
                skipped.append((s.pk, f'username conflict for {sid}'))
                continue
            u.username = sid
        # set password to student_id
        u.set_password(sid)
        u.save()
        s.user = u
        s.save()
        updated += 1
    else:
        if User.objects.filter(username=sid).exists():
            u = User.objects.get(username=sid)
            s.user = u
            s.save()
            u.set_password(sid)
            u.save()
            updated += 1
        else:
            u = User.objects.create(username=sid)
            u.set_password(sid)
            u.save()
            try:
                s.user = u
                s.save()
            except Exception:
                pass
            updated += 1

print('Done. updated=', updated, 'skipped=', len(skipped))
for s in skipped[:20]:
    print('Skipped:', s)
