import os,sys
sys.path.insert(0, r'd:\SmartExam')
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.contrib.auth import get_user_model
from exams.models import Teacher

User = get_user_model()

print('Starting teacher credential sync...')
updated = 0
skipped = []
for t in Teacher.objects.all():
    code = str(t.personnel_code).strip() if t.personnel_code else None
    if not code:
        skipped.append((t.pk, 'no personnel_code'))
        continue
    # If user exists linked
    if t.user:
        u = t.user
        if u.username != code:
            # check conflict
            if User.objects.filter(username=code).exclude(pk=u.pk).exists():
                skipped.append((t.pk, f'username conflict for {code}'))
                continue
            u.username = code
        # set password to personnel_code
        u.set_password(code)
        u.save()
        t.user = u
        t.save()
        updated += 1
    else:
        # create user if not exists
        if User.objects.filter(username=code).exists():
            # link existing user
            u = User.objects.get(username=code)
            t.user = u
            t.save()
            # reset password
            u.set_password(code)
            u.save()
            updated += 1
        else:
            u = User.objects.create(username=code)
            u.set_password(code)
            u.save()
            t.user = u
            t.save()
            updated += 1

print('Done. updated=', updated, 'skipped=', len(skipped))
for s in skipped[:20]:
    print('Skipped:', s)
