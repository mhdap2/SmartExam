# exams/models.py

from django.db import models
from django.contrib.auth import get_user_model
from django.db.models import Sum
from django.core.validators import MinValueValidator
import jdatetime
import datetime
from django.views.decorators.csrf import csrf_exempt

User = get_user_model()

class GradeLevel(models.Model):
    name = models.CharField(max_length=50, unique=True, verbose_name="پایه تحصیلی")

    class Meta:
        verbose_name = "پایه"
        verbose_name_plural = "پایه‌ها"

    def __str__(self):
        return self.name

class Major(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="رشته تحصیلی")

    class Meta:
        verbose_name = "رشته"
        verbose_name_plural = "رشته‌ها"

    def __str__(self):
        return self.name

class Classroom(models.Model):
    name = models.CharField(max_length=50, verbose_name="نام کلاس")
    grade = models.ForeignKey(GradeLevel, on_delete=models.CASCADE, verbose_name="پایه", null=True, blank=True)
    major = models.ForeignKey(Major, on_delete=models.CASCADE, verbose_name="رشته", null=True, blank=True)

    class Meta:
        verbose_name = "کلاس"
        verbose_name_plural = "کلاس‌ها"

    def __str__(self):
        return self.name

class Student(models.Model):
    first_name = models.CharField(max_length=50, verbose_name="نام")
    last_name = models.CharField(max_length=50, verbose_name="نام خانوادگی")
    student_id = models.CharField(max_length=20, unique=True, verbose_name="کد دانش‌آموزی")
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='student_profile')
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='students', verbose_name="کلاس")
    grade_level = models.ForeignKey(GradeLevel, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="پایه")
    major = models.ForeignKey(Major, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="رشته")
    force_password_change = models.BooleanField(default=True, verbose_name='اجبار به تغییر رمز در اولین ورود')

    class Meta:
        verbose_name = "دانش‌آموز"
        verbose_name_plural = "دانش‌آموزان"

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.student_id})"

class Teacher(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='teacher_profile', null=True, blank=True)
    first_name = models.CharField(max_length=50, verbose_name="نام")
    last_name = models.CharField(max_length=50, verbose_name="نام خانوادگی")
    personnel_code = models.CharField(max_length=20, unique=True, verbose_name="کد پرسنلی")
    force_password_change = models.BooleanField(default=True, verbose_name='اجبار به تغییر رمز در اولین ورود')

    class Meta:
        verbose_name = "دبیر"
        verbose_name_plural = "دبیران"

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

class Subject(models.Model):
    name = models.CharField(max_length=100, verbose_name="نام درس")
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='subjects', verbose_name="کلاس", null=True, blank=True)
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name='subjects', verbose_name="دبیر (مصحح اول)", null=True, blank=True)
    grader_second = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True, related_name='second_grader_subjects', verbose_name="مصحح دوم")
    grader_third = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True, related_name='third_grader_subjects', verbose_name="مصحح سوم")

    class Meta:
        verbose_name = "درس"
        verbose_name_plural = "دروس"

    def __str__(self):
        cls_name = self.classroom.name if self.classroom else '-'
        return f"{self.name} - {cls_name}"

class Exam(models.Model):
    title = models.CharField(max_length=100, verbose_name="عنوان آزمون")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='exams', verbose_name="درس")
    classrooms = models.ManyToManyField(Classroom, related_name='exams', verbose_name="کلاس‌های شرکت کننده")
    grader1 = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True, related_name='exams_as_grader1', verbose_name="مصحح اول")
    grader2 = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True, related_name='exams_as_grader2', verbose_name="مصحح دوم")
    grader3 = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True, related_name='exams_as_grader3', verbose_name="مصحح سوم")
    date = models.DateField(default=datetime.date.today, verbose_name="تاریخ برگزاری")
    is_active = models.BooleanField(default=True, verbose_name="فعال")

    class Meta:
        verbose_name = "آزمون"
        verbose_name_plural = "آزمون‌ها"

    def __str__(self):
        subj = self.subject.name if getattr(self, 'subject', None) else '-'
        return f"{self.title} ({subj})"

    def get_shamsi_date(self):
        try:
            jd = jdatetime.date.fromgregorian(date=self.date)
            return jd.strftime("%Y/%m/%d")
        except Exception:
            return str(self.date)

class Question(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions', verbose_name="آزمون")
    topic = models.CharField(max_length=200, verbose_name="مبحث سوال")
    score = models.FloatField(default=1.0, verbose_name="بارم")
    answer_lines = models.IntegerField(default=3, verbose_name="تعداد خطوط پاسخ")

    class Meta:
        verbose_name = "سوال"
        verbose_name_plural = "سوال‌ها"

    def __str__(self):
        return f"{self.topic} ({self.score})"

class AnswerSheet(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='answer_sheets', verbose_name="آزمون")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='answer_sheets', verbose_name="دانش‌آموز")
    scanned_image = models.ImageField(upload_to='scans/', null=True, blank=True, verbose_name="تصویر اسکن شده")
    total_score = models.FloatField(default=0.0, verbose_name="نمره کل")
    graded = models.BooleanField(default=False, verbose_name="تصحیح شده")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ایجاد")

    class Meta:
        verbose_name = "پاسخ‌برگ"
        verbose_name_plural = "پاسخ‌برگ‌ها"

    def __str__(self):
        return f"{self.student} - {self.exam}"

    def update_total_score(self):
        # محاسبه نمره کل فقط بر اساس نمرات مصحح اول (سطح 1)
        s = self.scores.filter(grader_level=1).aggregate(total=Sum('value'))['total'] or 0.0
        self.total_score = float(s)
        self.graded = True
        self.save()

class Score(models.Model):
    answer_sheet = models.ForeignKey(AnswerSheet, on_delete=models.CASCADE, related_name='scores', verbose_name="پاسخ‌برگ")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='scores', verbose_name="سوال")
    value = models.FloatField(default=0.0, verbose_name="نمره", validators=[MinValueValidator(0.0)])
    grader_level = models.IntegerField(default=1, verbose_name="سطح مصحح")
    comment = models.TextField(null=True, blank=True, verbose_name='یادداشت مصحح')

    class Meta:
        verbose_name = "نمره"
        verbose_name_plural = "نمرات"
        unique_together = ['answer_sheet', 'question', 'grader_level']

    def __str__(self):
        return f"{self.answer_sheet} - {self.question}: {self.value}"
        
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.grader_level == 1:
            self.answer_sheet.update_total_score()


class AnswerPage(models.Model):
    answer_sheet = models.ForeignKey(AnswerSheet, on_delete=models.CASCADE, related_name='pages', verbose_name='صفحات پاسخ‌برگ')
    page_number = models.PositiveIntegerField(default=1, verbose_name='شماره صفحه')
    scanned_image = models.ImageField(upload_to='scans/pages/', null=True, blank=True, verbose_name='تصویر صفحه')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'صفحه پاسخ‌برگ'
        verbose_name_plural = 'صفحات پاسخ‌برگ'
        ordering = ['page_number']

    def __str__(self):
        return f"{self.answer_sheet} - صفحه {self.page_number}"


class ReconcileLog(models.Model):
    answer_sheet = models.ForeignKey(AnswerSheet, on_delete=models.CASCADE, related_name='reconcile_logs', verbose_name='پاسخ‌برگ')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='reconcile_logs', verbose_name='سوال')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='کاربر')
    old_value = models.FloatField(null=True, blank=True, verbose_name='نمره قدیم')
    new_value = models.FloatField(null=True, blank=True, verbose_name='نمره جدید')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ تغییر')

    class Meta:
        verbose_name = 'لاگ آشتی نمرات'
        verbose_name_plural = 'لاگ‌های آشتی نمرات'

    def __str__(self):
        return f"Reconcile {self.answer_sheet} Q{self.question.id} by {self.user}" 


class AnalysisReport(AnswerSheet):
    """Proxy model used to expose analysis reports in the Django admin menu."""
    class Meta:
        proxy = True
        verbose_name = 'گزارش تجزیه و تحلیل'
        verbose_name_plural = 'گزارش‌های تجزیه و تحلیل'

@csrf_exempt
def my_view(request):
    ...
