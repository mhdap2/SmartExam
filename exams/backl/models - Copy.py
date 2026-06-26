# exams/models.py

from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator

User = get_user_model()

# ==========================================
# مدل‌های پایه (کلاس، دانش‌آموز، دبیر)
# ==========================================

class Classroom(models.Model):
    name = models.CharField(max_length=50, unique=True)  # مثل: 101, 102

    def __str__(self):
        return self.name

class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    student_id = models.CharField(max_length=20, unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='students')
    grade_level = models.CharField(max_length=50, blank=True)
    major = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.student_id})"

class Teacher(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    personnel_code = models.CharField(max_length=20, unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

# ==========================================
# مدل جدید: درس (Subject)
# ==========================================
class Subject(models.Model):
    name = models.CharField(max_length=100, verbose_name="نام درس")
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='subjects', verbose_name="کلاس")
    teacher = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True, related_name='subjects', verbose_name="دبیر مربوطه")

    class Meta:
        unique_together = ('name', 'classroom')

    def __str__(self):
        t_name = self.teacher.last_name if self.teacher else "بدون دبیر"
        return f"{self.name} ({self.classroom.name}) - {t_name}"

# ==========================================
# مدل‌های آزمون
# ==========================================

class Exam(models.Model):
    title = models.CharField(max_length=200)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='exams', null=True, blank=True, verbose_name="درس")
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='exams')
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, null=True, blank=True)

    date = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.title} - {self.classroom.name}"

class Question(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions')
    topic = models.CharField(max_length=200, verbose_name="مبحث")
    text = models.TextField(blank=True, null=True, verbose_name="متن سوال")
    score = models.FloatField(default=1.0)
    answer_lines = models.IntegerField(default=3)

    def __str__(self):
        return f"{self.topic} ({self.score})"

class AnswerSheet(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='answer_sheets')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='answer_sheets')
    scanned_image = models.ImageField(upload_to='answer_sheets/', null=True, blank=True)
    total_score = models.FloatField(default=0.0, null=True, blank=True)
    graded = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    # تغییر مهم: حذف unique_together برای اجازه دادن به ثبت چند صفحه پاسخبرگ
    # class Meta:
    #     unique_together = ['exam', 'student']

    def update_total_score(self):
        total = self.scores.aggregate(sum_scores=models.Sum('value'))['sum_scores'] or 0.0
        self.total_score = total
        self.graded = True
        self.save()

class Score(models.Model):
    answer_sheet = models.ForeignKey(AnswerSheet, on_delete=models.CASCADE, related_name='scores')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='assigned_scores')
    value = models.FloatField(validators=[MinValueValidator(0.0)])

    class Meta:
        unique_together = ['answer_sheet', 'question']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.answer_sheet.update_total_score()

class ExamGrader(models.Model):
    ROLE_CHOICES = (
        ('primary', 'مصحح اول (اصلی)'),
        ('reviewer', 'بازبین (مصحح دوم)'),
        ('final', 'مدیر / ناظر نهایی'),
    )

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='graders')
    grader = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assigned_exams')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='primary')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['exam', 'grader']
        verbose_name = "مصحح آزمون"
        verbose_name_plural = "مصححان آزمون"

    def __str__(self):
        return f"{self.grader.get_full_name()} - {self.exam.title} ({self.get_role_display()})"