import re
import os
from django.db import transaction
from exams.models import Teacher, Student
from django.contrib.auth import get_user_model

ROOT = r"d:\SmartExam"
EXAMS_URLS = os.path.join(ROOT, 'exams', 'urls.py')
TEMPLATE_DIRS = [os.path.join(ROOT, 'templates'), os.path.join(ROOT, 'exams', 'templates')]
IGNORE_DIRS = ['backup', 'venv', 'node_modules', '__pycache__']

name_re = re.compile(r"name\s*=\s*['\"]([a-zA-Z0-9_\-]+)['\"]")
url_tag_re = re.compile(r"\{%\s*url\s+['\"]([^'\"]+)['\"]")

# Collect names from exams/urls.py
with open(EXAMS_URLS, 'r', encoding='utf-8') as f:
    data = f.read()

names = set(name_re.findall(data))
print(f"Found {len(names)} url names in exams/urls.py")

# For safety, prefer longer names first
sorted_names = sorted(names, key=lambda s: -len(s))

changed_files = []
for base in TEMPLATE_DIRS:
    for dirpath, dirnames, filenames in os.walk(base):
        # skip ignored dirs
        if any(ignore in dirpath for ignore in IGNORE_DIRS):
            continue
        for fn in filenames:
            if not fn.endswith('.html'):
                continue
            path = os.path.join(dirpath, fn)
            with open(path, 'r', encoding='utf-8') as f:
                text = f.read()
            original = text
            # replace occurrences of {% url 'name' where name in names and not already prefixed with exams:
            def repl(match):
                target = match.group(1)
                if target.startswith('exams:'):
                    return match.group(0)
                if target in names:
                    # avoid old-style % formatting because template text may contain %
                    return "{% url 'exams:" + target + "'"
                return match.group(0)

            text = url_tag_re.sub(repl, text)
            if text != original:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(text)
                changed_files.append(path)

print(f"Updated {len(changed_files)} template files:")
for p in changed_files:
    print(' -', p)

User = get_user_model()

def show_problematic(prefix):
    for t in Teacher.objects.filter(personnel_code__startswith=prefix):
        print('Teacher:', t.pk, t.first_name, t.last_name, 'personnel_code=',repr(t.personnel_code), 'username=', getattr(t.user,'username',None))
    for s in Student.objects.filter(student_id__startswith=prefix):
        print('Student:', s.pk, s.first_name, s.last_name, 'student_id=',repr(s.student_id), 'username=', getattr(s.user,'username',None))

show_problematic('60010752')

def normalize(value):
    if isinstance(value, str) and value.endswith('.0'):
        return value[:-2]
    return value

with transaction.atomic():
    # Teachers
    for t in Teacher.objects.exclude(personnel_code__isnull=True):
        old = t.personnel_code.strip()
        new = normalize(old)
        if new != old:
            if User.objects.filter(username=new).exists():
                print('Conflict, skipping teacher', t.pk, old, '->', new)
                continue
            if t.user:
                t.user.username = new
                t.user.set_password(new)
                t.user.save()
            t.personnel_code = new
            t.save(update_fields=['personnel_code'])
            print('Teacher normalized:', old, '->', new)

    # Students
    for s in Student.objects.exclude(student_id__isnull=True):
        old = s.student_id.strip()
        new = normalize(old)
        if new != old:
            if User.objects.filter(username=new).exists():
                print('Conflict, skipping student', s.pk, old, '->', new)
                continue
            if s.user:
                s.user.username = new
                s.user.set_password(new)
                s.user.save()
            s.student_id = new
            s.save(update_fields=['student_id'])
            print('Student normalized:', old, '->', new)
