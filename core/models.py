from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _

# 1. مدیریت کاربران و نقش‌ها
class User(AbstractUser):
    class Roles(models.TextChoices):
        ADMIN = 'ADMIN', 'مدیر سیستم'
        TEACHER = 'TEACHER', 'دبیر'
        STUDENT = 'STUDENT', 'دانش‌آموز'

    role = models.CharField(max_length=10, choices=Roles.choices, default=Roles.STUDENT)
    national_code = models.CharField(max_length=10, unique=True, blank=True, null=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.username})"

# 2. کلاس‌ها و دروس
class Course(models.Model):
    name = models.CharField(max_length=100, verbose_name="نام درس")
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='teaching_courses', limit_choices_to={'role': 'TEACHER'})
    students = models.ManyToManyField(User, related_name='enrolled_courses', limit_choices_to={'role': 'STUDENT'})
    
    def __str__(self):
        return self.name

# 3. تعریف آزمون
class Exam(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    title = models.CharField(max_length=200, verbose_name="عنوان آزمون")
    date = models.DateTimeField()
    total_score = models.FloatField(default=20)
    
    def __str__(self):
        return f"{self.title} - {self.course.name}"

# 4. سوالات آزمون (با قابلیت تعیین فضا برای پاسخ)
class Question(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField(verbose_name="متن سوال")
    max_score = models.FloatField(verbose_name="بارم")
    order = models.PositiveIntegerField(default=1)
    response_lines = models.PositiveIntegerField(default=3, verbose_name="تعداد خطوط پاسخ")

# 5. پاسخبرگ (مهم برای اسکن و بارکد)
class AnswerSheet(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    # بارکد یکتا: ترکیبی از ID آزمون و ID دانش‌آموز
    barcode_id = models.CharField(max_length=50, unique=True, editable=False)
    
    # فایل اسکن شده که بعدا آپلود می‌شود
    scanned_image = models.ImageField(upload_to='scans/', blank=True, null=True)
    
    total_score_received = models.FloatField(default=0, blank=True, null=True)
    is_graded = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if not self.barcode_id:
            # تولید کد یکتا: EX{exam_id}-ST{student_id}
            self.barcode_id = f"EX{self.exam.id}-ST{self.student.id}"
        super().save(*args, **kwargs)

# 6. نمرات جزئی (برای هر سوال)
class QuestionGrade(models.Model):
    sheet = models.ForeignKey(AnswerSheet, on_delete=models.CASCADE, related_name='grades')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    score = models.FloatField(verbose_name="نمره کسب شده")
    teacher_comment = models.TextField(blank=True)
