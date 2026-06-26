# exams/admin.py

from django.contrib import admin
from .models import (
    GradeLevel, Major, Classroom, Student, Teacher, 
    Subject, Exam, Question, AnswerSheet, Score
)
from .models import AnalysisReport
from django.urls import path
from django.shortcuts import render
import os

@admin.register(GradeLevel)
class GradeLevelAdmin(admin.ModelAdmin):
    list_display = ['name']

@admin.register(Major)
class MajorAdmin(admin.ModelAdmin):
    list_display = ['name']

@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    list_display = ['name', 'grade', 'major']
    list_filter = ['grade', 'major']
    search_fields = ['name']

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['first_name', 'last_name', 'student_id', 'classroom']
    list_filter = ['classroom', 'grade_level', 'major']
    search_fields = ['last_name', 'student_id']

@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ['first_name', 'last_name', 'personnel_code', 'reset_link']
    search_fields = ['last_name', 'personnel_code']
    actions = ['reset_passwords']

    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('<int:teacher_id>/reset-password/', self.admin_site.admin_view(self.reset_password_view), name='exams_teacher_reset_password'),
        ]
        return custom_urls + urls

    def reset_password_view(self, request, teacher_id, *args, **kwargs):
        from django.shortcuts import get_object_or_404, redirect
        from django.contrib import messages
        teacher = get_object_or_404(Teacher, pk=teacher_id)
        if not request.user.has_perm('exams.change_teacher') and not request.user.is_superuser:
            messages.error(request, 'مجوز تغییر رمز برای شما وجود ندارد.')
            return redirect('..')
        if not teacher.user or not teacher.personnel_code:
            messages.error(request, 'این دبیر حساب کاربری یا کد پرسنلی ندارد.')
            return redirect('..')
        try:
            teacher.user.set_password(str(teacher.personnel_code).strip())
            teacher.user.save()
            messages.success(request, f'Password for {teacher.first_name} {teacher.last_name} reset to personnel_code.')
        except Exception as e:
            messages.error(request, f'خطا در تغییر رمز: {e}')
        return redirect('..')

    def reset_passwords(self, request, queryset):
        """Admin action: reset selected teachers' linked User password to their personnel_code."""
        from django.contrib import messages
        updated = 0
        skipped = 0
        for t in queryset:
            code = str(t.personnel_code).strip() if t.personnel_code else None
            if not code or not t.user:
                skipped += 1
                continue
            try:
                t.user.set_password(code)
                t.user.save()
                updated += 1
            except Exception:
                skipped += 1
        messages.info(request, f'Reset passwords for {updated} teachers; skipped {skipped}.')
    reset_passwords.short_description = 'Reset selected teachers passwords to personnel_code'

    def reset_link(self, obj):
        from django.urls import reverse
        if obj.user and obj.personnel_code:
            url = reverse('admin:exams_teacher_reset_password', args=[obj.pk])
            return f'<a class="button" href="{url}">تغییر رمز</a>'
        return '-' 
    reset_link.allow_tags = True
    reset_link.short_description = 'Reset'

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    # فیلد credits حذف شد و مصححین اضافه شدند
    list_display = ['name', 'classroom', 'teacher', 'grader_second', 'grader_third']
    list_filter = ['classroom']
    search_fields = ['name', 'teacher__last_name']

class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1

@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ['title', 'subject', 'date', 'is_active', 'grader1']
    list_filter = ['date', 'is_active', 'subject']
    search_fields = ['title']
    inlines = [QuestionInline]

class ScoreInline(admin.TabularInline):
    model = Score
    extra = 0
    readonly_fields = ['question', 'value', 'grader_level']
    can_delete = False

@admin.register(AnswerSheet)
class AnswerSheetAdmin(admin.ModelAdmin):
    list_display = ['student', 'exam', 'total_score', 'graded', 'created_at']
    list_filter = ['graded', 'exam']
    search_fields = ['student__last_name']
    inlines = [ScoreInline]

@admin.register(Score)
class ScoreAdmin(admin.ModelAdmin):
    list_display = ['answer_sheet', 'question', 'value', 'grader_level']
    list_filter = ['grader_level', 'question__exam']


# Add a simple admin-side link to analysis reports
def admin_reports_view(request):
    base = os.path.join(os.getcwd(), 'analysis_reports')
    items = []
    if os.path.exists(base):
        for name in sorted(os.listdir(base), reverse=True):
            p = os.path.join(base, name)
            if os.path.isdir(p):
                items.append({'ts': name, 'path': name})
    return render(request, 'analysis_reports_list.html', {'reports': items})


old_get_urls = admin.site.get_urls

def get_urls():
    urls = old_get_urls()
    custom = [
        path('analysis-reports/', admin.site.admin_view(admin_reports_view), name='analysis_reports_admin'),
    ]
    return custom + urls

admin.site.get_urls = get_urls


@admin.register(AnalysisReport)
class AnalysisReportAdmin(admin.ModelAdmin):
    list_display = []

    def changelist_view(self, request, extra_context=None):
        from django.shortcuts import redirect
        from django.urls import reverse
        return redirect(reverse('admin:analysis_reports_admin'))
