from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('exams', '0005_student_user_and_flags'),
    ]

    operations = [
        migrations.AddField(
            model_name='score',
            name='comment',
            field=models.TextField(blank=True, null=True, verbose_name='یادداشت مصحح'),
        ),
    ]
