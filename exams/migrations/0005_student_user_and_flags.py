from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def link_users(apps, schema_editor):
    Student = apps.get_model('exams', 'Student')
    Teacher = apps.get_model('exams', 'Teacher')
    app_label, model_name = settings.AUTH_USER_MODEL.split('.')
    User = apps.get_model(app_label, model_name)

    for s in Student.objects.all():
        if s.student_id:
            try:
                u = User.objects.filter(username=s.student_id).first()
                if u:
                    s.user_id = u.id
                    s.force_password_change = True
                    s.save()
            except Exception:
                continue

    for t in Teacher.objects.all():
        if t.personnel_code:
            try:
                u = User.objects.filter(username=t.personnel_code).first()
                if u:
                    t.user_id = u.id
                    t.force_password_change = True
                    t.save()
            except Exception:
                continue


def unlink_users(apps, schema_editor):
    Student = apps.get_model('exams', 'Student')
    Teacher = apps.get_model('exams', 'Teacher')
    for s in Student.objects.all():
        s.user = None
        s.force_password_change = False
        s.save()
    for t in Teacher.objects.all():
        t.user = None
        t.force_password_change = False
        t.save()


class Migration(migrations.Migration):

    dependencies = [
        ('exams', '0004_reconcilelog'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='student',
            name='user',
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='student_profile', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='student',
            name='force_password_change',
            field=models.BooleanField(default=True, verbose_name='اجبار به تغییر رمز در اولین ورود'),
        ),
        migrations.AddField(
            model_name='teacher',
            name='force_password_change',
            field=models.BooleanField(default=True, verbose_name='اجبار به تغییر رمز در اولین ورود'),
        ),
        migrations.RunPython(link_users, unlink_users),
    ]
