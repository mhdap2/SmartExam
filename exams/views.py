# exams/views.py

import io
import os
import pandas as pd
import jdatetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView, ListView, CreateView, UpdateView, DeleteView
from django.contrib import messages
from django.http import HttpResponse
from django.http import JsonResponse
import openpyxl
from openpyxl.utils import get_column_letter
from django.db.models import Sum, Count, Q
from django.conf import settings
from django.urls import reverse_lazy
from django.forms import modelformset_factory
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile

# PDF & Barcode Imports
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.graphics.barcode import code128
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image
try:
    from pyzbar.pyzbar import decode as zbar_decode
except Exception:
    zbar_decode = None
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.csrf import csrf_exempt
import json
import csv
import datetime
from django.contrib.auth.views import PasswordChangeView
from django.urls import reverse_lazy
from django.db.models import Avg
from django.http import FileResponse

# Local Imports
from .models import (
    Teacher, Student, Classroom, Exam, Question, 
    AnswerSheet, Score, Subject, User
)
from .forms import (
    ExamForm, QuestionFormSet, StudentForm, TeacherForm, 
    ClassroomForm, SubjectForm, ScoreForm, ExcelUploadForm
)
from django.db.models import StdDev

from django.utils.decorators import method_decorator


# ==========================================
# 0. UTILS (PDF & HELPER FUNCTIONS)
# ==========================================

def reshape_farsi(text):
    if not text: return ""
    try:
        reshaped = arabic_reshaper.reshape(str(text))
        return get_display(reshaped)
    except:
        return text

def get_shamsi_date(g_date=None):
    if g_date:
        if isinstance(g_date, str):
            try:
                j_date = jdatetime.date.fromgregorian(date=jdatetime.datetime.strptime(g_date, "%Y-%m-%d").date())
            except: return g_date
        else:
            j_date = jdatetime.date.fromgregorian(date=g_date)
        return j_date.strftime("%Y/%m/%d")

    jdate = jdatetime.date.today()
    return jdate.strftime("%Y/%m/%d")

def is_admin(user):
    return user.is_superuser or user.is_staff

def is_teacher(user):
    return hasattr(user, 'teacher_profile')


class AdminRequiredMixin(LoginRequiredMixin):
    """Mixin to restrict access to admin users (superuser or staff)."""
    @method_decorator(user_passes_test(lambda u: u.is_superuser or u.is_staff))
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)


def check_exam_access(user, exam):
    # Admins always allowed
    if user.is_superuser or user.is_staff:
        return True
    # Teacher: allowed if subject teacher or assigned grader
    if hasattr(user, 'teacher_profile') and user.teacher_profile:
        t = user.teacher_profile
        if exam.subject and getattr(exam.subject, 'teacher', None) and exam.subject.teacher == t:
            return True
        if exam.grader1_id == getattr(t, 'id', None) or exam.grader2_id == getattr(t, 'id', None) or exam.grader3_id == getattr(t, 'id', None):
            return True
    # Student: allowed if student's classroom is participating
    if hasattr(user, 'student_profile') and user.student_profile:
        s = user.student_profile
        if s.classroom and s.classroom in exam.classrooms.all():
            return True
        # if answer sheet exists for this student in this exam, allow access
        if AnswerSheet.objects.filter(exam=exam, student=s).exists():
            return True
    return False

# ==========================================
# 1. DASHBOARD
# ==========================================

# exams/views.py (قسمت dashboard)

@login_required
def dashboard(request):
    user = request.user

    # اگر کاربر ادمین است: آمار کلی
    if user.is_superuser or user.is_staff:
        student_count = Student.objects.count()
        teacher_count = Teacher.objects.count()
        exam_count = Exam.objects.count()
        subject_count = Subject.objects.count()
        classroom_count = Classroom.objects.count()
        recent_exams = Exam.objects.all().order_by('-date')[:6]
        students_per_class = Classroom.objects.annotate(num_students=Count('students')).values('name', 'num_students')
        labels = [c['name'] for c in students_per_class]
        values = [c['num_students'] or 0 for c in students_per_class]
        context = {
            'student_count': student_count,
            'teacher_count': teacher_count,
            'exam_count': exam_count,
            'subject_count': subject_count,
            'classroom_count': classroom_count,
            'recent_exams': recent_exams,
            'chart_labels': labels,
            'chart_values': values,
        }
        return render(request, 'dashboard_clean.html', context)

    # اگر کاربر دبیر است: نمایش آزمون‌های خودش
    if hasattr(user, 'teacher_profile') and user.teacher_profile:
        teacher = user.teacher_profile
        exams_qs = Exam.objects.filter(
            subject__teacher=teacher
        ) | Exam.objects.filter(grader1=teacher) | Exam.objects.filter(grader2=teacher) | Exam.objects.filter(grader3=teacher)
        exams_qs = exams_qs.distinct().order_by('-date')
        data = []
        for exam in exams_qs:
            sheets = AnswerSheet.objects.filter(exam=exam)
            avg = sheets.aggregate(avg=Avg('total_score'))['avg']
            data.append({'exam': exam, 'sheets_count': sheets.count(), 'avg_score': avg or 0.0})
        return render(request, 'teacher_dashboard.html', {'data': data})

    # اگر کاربر دانش‌آموز است: نمایش پاسخ‌برگ‌های خودش
    if hasattr(user, 'student_profile') and user.student_profile:
        student = user.student_profile
        results = AnswerSheet.objects.filter(student=student).select_related('exam').order_by('-created_at')
        return render(request, 'student_dashboard.html', {'results': results})

    # در غیر این صورت (مثلاً کاربر عادی) به لیست آزمون‌ها هدایت شود
    messages.warning(request, 'نقش شما مشخص نیست. لطفاً با مدیر تماس بگیرید.')
    return redirect('exams:exam_list')

# ==========================================
# 2. CLASSROOM MANAGEMENT
# ==========================================

class ClassroomListView(LoginRequiredMixin, ListView):
    model = Classroom
    template_name = 'classroom_list.html'
    context_object_name = 'classrooms'
    ordering = ['name']

class ClassroomCreateView(AdminRequiredMixin, CreateView):
    model = Classroom
    form_class = ClassroomForm
    template_name = 'classroom_form.html'
    success_url = reverse_lazy('exams:classroom_list')

    def form_valid(self, form):
        messages.success(self.request, 'کلاس با موفقیت ایجاد شد.')
        return super().form_valid(form)

class ClassroomUpdateView(AdminRequiredMixin, UpdateView):
    model = Classroom
    form_class = ClassroomForm
    template_name = 'classroom_form.html'
    success_url = reverse_lazy('exams:classroom_list')

class ClassroomDeleteView(AdminRequiredMixin, DeleteView):
    model = Classroom
    template_name = 'classroom_confirm_delete.html'
    success_url = reverse_lazy('exams:classroom_list')

# ==========================================
# 3. SUBJECT MANAGEMENT
# ==========================================

class SubjectListView(LoginRequiredMixin, ListView):
    model = Subject
    template_name = 'subject_list.html'
    context_object_name = 'subjects'

class SubjectCreateView(AdminRequiredMixin, CreateView):
    model = Subject
    form_class = SubjectForm
    template_name = 'subject_form.html'
    success_url = reverse_lazy('exams:subject_list')

    def form_valid(self, form):
        messages.success(self.request, 'درس جدید ایجاد شد.')
        return super().form_valid(form)

class SubjectUpdateView(AdminRequiredMixin, UpdateView):
    model = Subject
    form_class = SubjectForm
    template_name = 'subject_form.html'
    success_url = reverse_lazy('exams:subject_list')

class SubjectDeleteView(AdminRequiredMixin, DeleteView):
    model = Subject
    template_name = 'subject_confirm_delete.html'
    success_url = reverse_lazy('exams:subject_list')

# ==========================================
# 4. STUDENT & TEACHER MANAGEMENT
# ==========================================

class StudentListView(LoginRequiredMixin, ListView):
    model = Student
    template_name = 'student_list.html'
    context_object_name = 'students'

class TeacherListView(LoginRequiredMixin, ListView):
    model = Teacher
    template_name = 'teacher_list.html'
    context_object_name = 'teachers'

# ==========================================
# 5. EXAM MANAGEMENT (NEW LOGIC)
# ==========================================

@login_required
def exam_list(request):
    if is_admin(request.user):
        exams = Exam.objects.all().order_by('-date')
    elif is_teacher(request.user):
        teacher = request.user.teacher_profile
        exams = Exam.objects.filter(
            subject__teacher=teacher
        ) | Exam.objects.filter(grader1=teacher) | Exam.objects.filter(grader2=teacher) | Exam.objects.filter(grader3=teacher)
        exams = exams.distinct().order_by('-date')
    else:
        exams = Exam.objects.none()
    return render(request, 'exam_list.html', {'exams': exams})

@login_required
def exam_create_view(request):
    # Only staff or superusers may create exams (assign graders)
    if not is_admin(request.user):
        messages.error(request, 'فقط مدیر یا کاربر با دسترسی می‌تواند آزمون ایجاد کند.')
        return redirect('exams:exam_list')

    if request.method == 'POST':
        form = ExamForm(request.POST)
        formset = QuestionFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            exam = form.save(commit=False)
            # If grader1 not set, fall back to subject's default teacher
            if not exam.grader1 and exam.subject and getattr(exam.subject, 'teacher', None):
                exam.grader1 = exam.subject.teacher
            exam.save()
            form.save_m2m()
            questions = formset.save(commit=False)
            for question in questions:
                question.exam = exam
                question.save()
            formset.save_m2m()
            messages.success(request, 'آزمون با موفقیت ایجاد شد.')
            return redirect('exams:exam_edit', exam.id)
    else:
        form = ExamForm()
        formset = QuestionFormSet()
    
    return render(request, 'exam_form.html', {'form': form, 'formset': formset})

@login_required
def exam_edit_view(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id)
    # Only staff or superusers may edit exam meta (including graders)
    if not is_admin(request.user):
        messages.error(request, 'فقط مدیر یا کاربر با دسترسی می‌تواند آزمون را ویرایش کند.')
        return redirect('exams:exam_list')

    if request.method == 'POST':
        form = ExamForm(request.POST, instance=exam)
        formset = QuestionFormSet(request.POST, instance=exam)
        if form.is_valid() and formset.is_valid():
            exam = form.save(commit=False)
            # Ensure grader1 defaults to subject teacher if cleared
            if not exam.grader1 and exam.subject and getattr(exam.subject, 'teacher', None):
                exam.grader1 = exam.subject.teacher
            exam.save()
            form.save_m2m()
            formset.save()
            messages.success(request, 'آزمون ویرایش شد.')
            return redirect('exams:exam_list')
    else:
        form = ExamForm(instance=exam)
        formset = QuestionFormSet(instance=exam)
    
    return render(request, 'exam_form.html', {'form': form, 'formset': formset})

# ==========================================
# 6. GRADING SYSTEM (BLIND GRADING)
# ==========================================

@login_required
def grade_exam_view(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id)
    # permission: only admins or teachers related to this exam
    if not check_exam_access(request.user, exam):
        messages.error(request, "دسترسی غیرمجاز")
        return redirect('exams:exam_list')

    # Determine Grader Level
    grader_level = 0
    if hasattr(request.user, 'teacher_profile'):
        teacher = request.user.teacher_profile
        if exam.grader1 == teacher: grader_level = 1
        elif exam.grader2 == teacher: grader_level = 2
        elif exam.grader3 == teacher: grader_level = 3
    
    if grader_level == 0 and request.user.is_superuser:
        grader_level = 1 # Admin defaults to level 1 if not assigned

    if grader_level == 0:
         messages.error(request, "شما مصحح این آزمون نیستید.")
         return redirect('exams:exam_list')

    # Ensure AnswerSheets exist for all students in classrooms
    for classroom in exam.classrooms.all():
        for student in classroom.students.all():
            try:
                AnswerSheet.objects.get_or_create(exam=exam, student=student)
            except AnswerSheet.MultipleObjectsReturned:
                # If duplicates exist, keep the oldest and remove extras to restore consistency
                sheets = list(AnswerSheet.objects.filter(exam=exam, student=student).order_by('created_at'))
                if sheets:
                    keeper = sheets[0]
                    for dup in sheets[1:]:
                        try:
                            dup.delete()
                        except Exception:
                            pass

    answer_sheets = AnswerSheet.objects.filter(exam=exam).select_related('student')

    return render(request, 'grade_list.html', {
        'exam': exam,
        'answer_sheets': answer_sheets,
        'grader_level': grader_level
    })

@login_required
def grade_student_view(request, answer_sheet_id):
    sheet = get_object_or_404(AnswerSheet, id=answer_sheet_id)
    exam = sheet.exam
    # permission: only admins or teachers related to this exam
    if not check_exam_access(request.user, exam):
        messages.error(request, "شما مجوز تصحیح این پاسخ‌برگ را ندارید.")
        return redirect('exams:exam_list')
    
    # Determine Grader Level again for security
    grader_level = 0
    if hasattr(request.user, 'teacher_profile'):
        teacher = request.user.teacher_profile
        if exam.grader1_id == teacher.id:
            grader_level = 1
        elif exam.grader2_id == teacher.id:
            grader_level = 2
        elif exam.grader3_id == teacher.id:
            grader_level = 3
    if request.user.is_superuser:
        # superuser can act as grader1 by default
        if grader_level == 0:
            grader_level = 1

    if grader_level == 0:
        messages.error(request, "شما مجوز تصحیح این پاسخ‌برگ را ندارید.")
        return redirect('exams:exam_list')

    questions = list(exam.questions.all().order_by('id'))

    # Load answer pages ordered by page_number for multi-page sheets
    pages = list(sheet.pages.all().order_by('page_number'))

    # Pre-create score objects if they don't exist
    for q in questions:
        Score.objects.get_or_create(answer_sheet=sheet, question=q, grader_level=grader_level)

    # Build questions_data for template: include saved score for this grader
    questions_data = []
    for q in questions:
        sc = Score.objects.filter(answer_sheet=sheet, question=q, grader_level=grader_level).first()
        saved_score = sc.value if sc else ''
        questions_data.append({'obj': q, 'saved_score': saved_score})

    # Use the unified exam_grade_form.html template (AJAX saves to API)
    return render(request, 'exam_grade_form.html', {
        'sheet': sheet,
        'student': sheet.student,
        'exam': exam,
        'questions_data': questions_data,
        'current_level': grader_level,
        'can_edit': True if grader_level > 0 else False,
        'pages': pages,
    })

# ==========================================
# 7. EXCEL IMPORTS (RESTORED)
# ==========================================

@login_required
def import_teachers_view(request):
    if request.method == 'POST':
        form = ExcelUploadForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                df = pd.read_excel(request.FILES['file'])
                df.columns = [str(c).replace('ی','ی').replace('ک','ک').strip() for c in df.columns]
                c=0
                for _, row in df.iterrows():
                    p_code = str(row.get('کد پرسنلی', '')).strip()
                    if not p_code: continue
                    u, created = User.objects.get_or_create(username=p_code)
                    if created:
                        u.set_password(p_code)
                        u.first_name = str(row.get('نام',''))
                        u.last_name = str(row.get('نام خانوادگی',''))
                        u.save()
                    Teacher.objects.update_or_create(personnel_code=p_code, defaults={'user': u, 'first_name': u.first_name, 'last_name': u.last_name})
                    c+=1
                messages.success(request, f'{c} دبیر وارد شدند.')
                return redirect('exams:teacher_list')
            except Exception as e: messages.error(request, str(e))
    return render(request, 'import_form.html', {'form': ExcelUploadForm(), 'title': 'ایمپورت دبیران'})

@login_required
def import_students_view(request):
    if request.method == 'POST':
        form = ExcelUploadForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                df = pd.read_excel(request.FILES['file'])
                df.columns = [str(c).replace('ی','ی').replace('ک','ک').strip() for c in df.columns]
                c=0
                for _, row in df.iterrows():
                    sid = str(row.get('کد دانش آموزی', '')).strip()
                    cls_name = str(row.get('کلاس', '')).strip()
                    if not sid or not cls_name: continue

                    classroom, _ = Classroom.objects.get_or_create(name=cls_name)
                    Student.objects.update_or_create(
                        student_id=sid,
                        defaults={'first_name': str(row.get('نام','')), 'last_name': str(row.get('نام خانوادگی','')), 'classroom': classroom}
                    )
                    c+=1
                messages.success(request, f'{c} دانش‌آموز وارد شدند.')
                return redirect('exams:student_list')
            except Exception as e: messages.error(request, str(e))
    return render(request, 'import_form.html', {'form': ExcelUploadForm(), 'title': 'ایمپورت دانش‌آموزان'})

# ==========================================
# 8. PDF GENERATION (RESTORED)
# ==========================================

@login_required
def generate_exam_pdf_view(request, exam_id):
    exam = get_object_or_404(Exam, pk=exam_id)
    # permission: only admins or teachers related to this exam
    if not check_exam_access(request.user, exam):
        messages.error(request, 'شما مجوز دانلود پاسخبرگ این آزمون را ندارید.')
        return redirect('exams:exam_list')
    questions = exam.questions.all()
    
    # Get all students from all assigned classrooms
    students = Student.objects.filter(classroom__in=exam.classrooms.all()).order_by('classroom', 'last_name')
    
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    margin = 10 * mm

    # Font handling
    try:
        # Look for common locations for Persian fonts in the project
        candidates = [
            os.path.join(settings.BASE_DIR, 'Vazir.ttf'),
            os.path.join(settings.BASE_DIR, 'static', 'fonts', 'Vazir.ttf'),
            os.path.join(settings.BASE_DIR, 'static', 'Vazir.ttf'),
        ]
        # include STATIC_ROOT and STATICFILES_DIRS if available
        if getattr(settings, 'STATIC_ROOT', None):
            candidates.append(os.path.join(settings.STATIC_ROOT, 'fonts', 'Vazir.ttf'))
            candidates.append(os.path.join(settings.STATIC_ROOT, 'Vazir.ttf'))
        for d in getattr(settings, 'STATICFILES_DIRS', []):
            candidates.append(os.path.join(d, 'fonts', 'Vazir.ttf'))
            candidates.append(os.path.join(d, 'Vazir.ttf'))

        found = None
        for p in candidates:
            if p and os.path.exists(p):
                found = p
                break

        if found:
            try:
                pdfmetrics.registerFont(TTFont('Vazir', found))
                font_name = 'Vazir'
            except Exception:
                font_name = 'Helvetica'
        else:
            # try BNazanin (present in static/fonts) as fallback
            bn = os.path.join(settings.BASE_DIR, 'static', 'fonts', 'BNazanin.ttf')
            if os.path.exists(bn):
                try:
                    pdfmetrics.registerFont(TTFont('BNazanin', bn))
                    font_name = 'BNazanin'
                except Exception:
                    font_name = 'Helvetica'
            else:
                font_name = 'Helvetica'
    except Exception:
        font_name = 'Helvetica'

    def draw_header(canvas_obj, student_obj, page_num=1):
        header_h = 35 * mm
        top_y = height - margin
        canvas_obj.setLineWidth(1)
        canvas_obj.rect(margin, top_y - header_h, width - 2*margin, header_h)
        canvas_obj.setFont(font_name, 11)

        r_x = width - margin - 5*mm
        # Right Side Info
        canvas_obj.drawRightString(r_x, top_y - 8*mm, reshape_farsi(f"نام: {student_obj.first_name} {student_obj.last_name}"))
        canvas_obj.drawRightString(r_x, top_y - 16*mm, reshape_farsi(f"کلاس: {student_obj.classroom.name if student_obj.classroom else '-'}"))
        canvas_obj.drawRightString(r_x, top_y - 24*mm, reshape_farsi(f"شماره: {student_obj.student_id}"))

        # Left Side Info
        l_x = margin + 5*mm
        canvas_obj.drawString(l_x, top_y - 8*mm, reshape_farsi(f"تاریخ: {get_shamsi_date(exam.date)}"))
        canvas_obj.drawString(l_x, top_y - 16*mm, reshape_farsi(f"آزمون: {exam.title}"))

        # Barcode
        barcode_val = str(student_obj.student_id) if student_obj.student_id else "000000"
        bc = code128.Code128(barcode_val, barWidth=1.7, barHeight=15*mm)
        bc_x = (width / 2) - (bc.width / 2)
        bc_y = top_y - header_h + 5*mm
        
        try:
            bc.drawOn(canvas_obj, bc_x, bc_y)
            canvas_obj.setFont("Helvetica", 9)
            canvas_obj.drawCentredString(width/2, bc_y - 3*mm, barcode_val)
        except: pass

        return top_y - header_h - 5*mm

    if not students.exists():
        # Dummy student for preview
        class Dummy:
            first_name="نمونه"; last_name="دانش‌آموز"; student_id="000000"; classroom=exam.classrooms.first()
        students = [Dummy()]

    for student in students:
        current_y = draw_header(c, student, page_num=1)
        c.setFont(font_name, 11)
        c.setFillColorRGB(0, 0, 0)
        
        for idx, q in enumerate(questions, 1):
            needed_space = (q.answer_lines * 10 * mm) + 15 * mm
            if current_y - needed_space < margin:
                c.showPage()
                current_y = draw_header(c, student)
                c.setFont(font_name, 11)

            q_text = reshape_farsi(f"{idx}- {q.topic} (بارم: {q.score})")
            c.drawRightString(width - margin - 5*mm, current_y, q_text)
            current_y -= 8*mm

            c.setLineWidth(0.5)
            c.setDash(1, 3)
            c.setStrokeColorRGB(0.5, 0.5, 0.5)
            for _ in range(q.answer_lines):
                c.line(margin + 5*mm, current_y, width - margin - 5*mm, current_y)
                current_y -= 10*mm
            c.setDash([])
            c.setStrokeColorRGB(0, 0, 0)
            current_y -= 5*mm

        c.showPage()

    c.save()
    buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')


# ==========================================
# 9. ADDITIONAL SMALL VIEWS (DETAIL, SCAN, UPLOAD)
# ==========================================

@login_required
def exam_detail(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id)
    if not check_exam_access(request.user, exam):
        messages.error(request, 'شما مجوز مشاهده این آزمون را ندارید.')
        return redirect('exams:exam_list')
    return render(request, 'exam_detail.html', {'exam': exam})


@login_required
def student_dashboard_view(request):
    # Show only the current student's answer sheets
    user = request.user
    if not hasattr(user, 'student_profile'):
        messages.error(request, 'این صفحه فقط برای دانش‌آموزان در دسترس است.')
        return redirect('exams:exam_list')

    student = user.student_profile
    results = AnswerSheet.objects.filter(student=student).select_related('exam').order_by('-created_at')
    return render(request, 'student_dashboard.html', {'results': results})


@login_required
def student_answer_sheet_view(request, answer_sheet_id):
    sheet = get_object_or_404(AnswerSheet, id=answer_sheet_id)
    # Allow only the owning student or admins/staff
    user = request.user
    if not (user.is_superuser or user.is_staff):
        if not hasattr(user, 'student_profile') or user.student_profile.id != sheet.student.id:
            messages.error(request, 'شما مجوز مشاهدهٔ این صفحه را ندارید.')
            return redirect('exams:student_dashboard')

    exam = sheet.exam
    questions = list(exam.questions.all().order_by('id'))

    q_rows = []
    for q in questions:
        row = {'question': q, 'max_score': q.score}
        for lvl in (1,2,3,0):
            sc = Score.objects.filter(answer_sheet=sheet, question=q, grader_level=lvl).first()
            row[f'score_{lvl}'] = sc.value if sc else None
            row[f'comment_{lvl}'] = sc.comment if sc and getattr(sc, 'comment', None) else ''
        q_rows.append(row)

    # simple analytics: reuse small parts of exam_analytics_view to provide recommendations
    recommendations = []
    # participation note
    expected_students_qs = Student.objects.filter(classroom__in=exam.classrooms.all()).distinct()
    expected_students = expected_students_qs.count()
    total_sheets = AnswerSheet.objects.filter(exam=exam).count()
    participation_pct = (total_sheets / expected_students * 100.0) if expected_students else 0.0
    if expected_students and participation_pct < 70:
        recommendations.append(f'پوشش کم پاسخبرگ‌ها: تنها {int(participation_pct)}% از دانش‌آموزان پاسخبرگ ارسال کرده‌اند.')

    context = {
        'sheet': sheet,
        'exam': exam,
        'q_rows': q_rows,
        'recommendations': recommendations,
    }
    return render(request, 'student_answer_sheet.html', context)


@login_required
def teacher_dashboard_view(request):
    user = request.user
    if not hasattr(user, 'teacher_profile') or not user.teacher_profile:
        messages.error(request, 'این صفحه فقط برای دبیران در دسترس است.')
        return redirect('exams:exam_list')

    teacher = user.teacher_profile
    # Exams where teacher is subject teacher or assigned grader
    exams_qs = Exam.objects.filter(
        subject__teacher=teacher
    ) | Exam.objects.filter(grader1=teacher) | Exam.objects.filter(grader2=teacher) | Exam.objects.filter(grader3=teacher)
    exams_qs = exams_qs.distinct().order_by('-date')

    data = []
    for exam in exams_qs:
        sheets = AnswerSheet.objects.filter(exam=exam)
        avg = sheets.aggregate(avg=Avg('total_score'))['avg']
        data.append({'exam': exam, 'sheets_count': sheets.count(), 'avg_score': avg or 0.0})

    return render(request, 'teacher_dashboard.html', {'data': data})


@login_required
def exam_analytics_view(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id)
    # permission: only admins or teachers related to this exam
    if not check_exam_access(request.user, exam):
        messages.error(request, 'شما مجوز مشاهدهٔ آمار این آزمون را ندارید.')
        return redirect('exams:exam_list')

    questions = list(exam.questions.all().order_by('id'))
    # Build per-question stats per grader level
    q_labels = []
    grader_levels = [1,2,3]
    stats = {lvl: [] for lvl in grader_levels}
    counts = {lvl: [] for lvl in grader_levels}
    stds = {lvl: [] for lvl in grader_levels}
    comments_by_q = []

    for q in questions:
        q_labels.append(q.topic)
        for lvl in grader_levels:
            qs = Score.objects.filter(question=q, grader_level=lvl)
            avg = qs.aggregate(avg=Avg('value'))['avg'] or 0.0
            cnt = qs.count()
            sd = qs.aggregate(sd=StdDev('value'))['sd'] or 0.0
            stats[lvl].append(round(avg,2))
            counts[lvl].append(cnt)
            stds[lvl].append(round(sd,2))
        # collect comments grouped by question
        q_comments = []
        scs = Score.objects.filter(question=q).exclude(comment__isnull=True).exclude(comment__exact='')
        for sc in scs.select_related('answer_sheet__student'):
            commenter = None
            if sc.answer_sheet and sc.answer_sheet.student:
                commenter = sc.answer_sheet.student.first_name + ' ' + sc.answer_sheet.student.last_name
            q_comments.append({'grader_level': sc.grader_level, 'comment': sc.comment, 'by': commenter})
        comments_by_q.append(q_comments)

    # Automated suggestions (rule-based)
    recommendations = []
    # participation
    expected_students_qs = Student.objects.filter(classroom__in=exam.classrooms.all()).distinct()
    expected_students = expected_students_qs.count()
    total_sheets = AnswerSheet.objects.filter(exam=exam).count()
    participation_pct = (total_sheets / expected_students * 100.0) if expected_students else 0.0
    if expected_students and participation_pct < 70:
        recommendations.append(f'پوشش کم پاسخبرگ‌ها: تنها {int(participation_pct)}% از دانش‌آموزان پاسخبرگ ارسال کرده‌اند؛ بررسی روش جمع‌آوری یا تکرار اسکن پیشنهاد می‌شود.')

    # per-question rules
    per_question_recs = []
    for idx, q in enumerate(questions):
        recs = []
        max_score = q.score or 1.0
        # compute avg across graders
        avg_all = 0.0
        cnt_all = 0
        avg_vals = []
        for lvl in grader_levels:
            v = stats[lvl][idx]
            avg_vals.append(v)
            avg_all += v * counts[lvl][idx]
            cnt_all += counts[lvl][idx]
        avg_overall = (avg_all / cnt_all) if cnt_all else 0.0
        avg_pct = (avg_overall / max_score * 100.0) if max_score else 0.0
        if avg_pct < 50:
            recs.append('میانگین پایین: محتوای آموزشی مرتبط با این مبحث تقویت شود.')
        # disagreement between graders
        if avg_vals:
            diff = max(avg_vals) - min(avg_vals)
            if diff > (0.25 * max_score):
                recs.append('اختلاف زیاد بین مصححین: بازبینی کلید نمره‌دهی و راهنمای مصححین پیشنهاد می‌شود.')
        # high variability
        sd_mean = (stds[1][idx] + stds[2][idx] + stds[3][idx]) / 3.0 if questions else 0.0
        if sd_mean > (0.2 * max_score):
            recs.append('پراکندگی بالا در نمرات: سوال ممکن است مبهم باشد یا پاسخ‌های متنوع داشته باشد؛ بازنگری کنید.')

        per_question_recs.append({'question': q, 'recs': recs, 'avg': avg_overall, 'avg_pct': round(avg_pct,1)})

    # Prioritize recommendations
    if not recommendations and not any(p['recs'] for p in per_question_recs):
        recommendations.append('اطلاعات نشان‌دهندهٔ نقاط بحرانی خاصی نیست؛ با این حال پایش مداوم پیشنهاد می‌شود.')

    context = {
        'exam': exam,
        'q_labels': q_labels,
        'stats': stats,
        'counts': counts,
        'stds': stds,
        'comments_by_q': zip(questions, comments_by_q),
        'recommendations': recommendations,
        'per_question_recs': per_question_recs,
    }
    return render(request, 'exam_analytics.html', context)


@login_required
def student_topic_progress_view(request, student_id):
    """Show per-topic progress for a student compared with class averages."""
    try:
        student = Student.objects.get(student_id=student_id)
    except Student.DoesNotExist:
        messages.error(request, 'دانش‌آموز یافت نشد.')
        return redirect('exams:student_list')

    # permission: student himself, related teacher, or admin
    user = request.user
    allowed = False
    if user.is_superuser or user.is_staff:
        allowed = True
    if hasattr(user, 'student_profile') and user.student_profile and user.student_profile.student_id == student_id:
        allowed = True
    if hasattr(user, 'teacher_profile') and user.teacher_profile:
        t = user.teacher_profile
        # teacher may view if they teach in student's classroom or are assigned grader for an exam the student attends
        teaches = Subject.objects.filter(teacher=t, classroom=student.classroom).exists()
        grades = Exam.objects.filter(classrooms=student.classroom).filter(Q(grader1=t) | Q(grader2=t) | Q(grader3=t)).exists()
        if teaches or grades:
            allowed = True

    if not allowed:
        messages.error(request, 'شما مجوز مشاهدهٔ روند پیشرفت این دانش‌آموز را ندارید.')
        return redirect('exams:student_list')

    # gather student's scores per topic
    student_scores = Score.objects.filter(answer_sheet__student=student).select_related('question')
    topic_map = {}
    for sc in student_scores:
        topic = sc.question.topic or 'بدون مبحث'
        if topic not in topic_map:
            topic_map[topic] = {'sum': 0.0, 'count': 0}
        topic_map[topic]['sum'] += sc.value
        topic_map[topic]['count'] += 1

    labels = []
    student_avgs = []
    class_avgs = []
    counts = []

    for topic, data in sorted(topic_map.items(), key=lambda x: x[0]):
        labels.append(topic)
        avg = data['sum'] / data['count'] if data['count'] else 0.0
        student_avgs.append(round(avg, 2))
        counts.append(data['count'])
        # class average for same topic across all scores
        class_qs = Score.objects.filter(question__topic=topic)
        class_avg = class_qs.aggregate(avg=Avg('value'))['avg'] or 0.0
        class_avgs.append(round(class_avg, 2))

    import json as _json
    rows = []
    for i, lab in enumerate(labels):
        rows.append({'topic': lab, 'student_avg': student_avgs[i], 'class_avg': class_avgs[i], 'n': counts[i]})

    context = {
        'student': student,
        'labels': labels,
        'student_avgs': student_avgs,
        'class_avgs': class_avgs,
        'counts': counts,
        'rows': rows,
        'labels_json': _json.dumps(labels, ensure_ascii=False),
        'student_avgs_json': _json.dumps(student_avgs),
        'class_avgs_json': _json.dumps(class_avgs),
    }
    return render(request, 'student_topic_progress.html', context)


@login_required
def analytics_data(request):
    """Return JSON analytics data. Supports teacher dashboard and student quick data.
    Params:
      mode=teacher|student
      exam_id (optional)
      from_date, to_date (optional, YYYY-MM-DD)
    """
    mode = request.GET.get('mode', 'teacher')
    exam_id = request.GET.get('exam_id')
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')

    if mode == 'teacher':
        # For teacher: return exams list (title, date, avg)
        user = request.user
        if not hasattr(user, 'teacher_profile'):
            return JsonResponse({'error': 'forbidden'}, status=403)
        t = user.teacher_profile
        exams_qs = Exam.objects.filter(subject__teacher=t) | Exam.objects.filter(grader1=t) | Exam.objects.filter(grader2=t) | Exam.objects.filter(grader3=t)
        exams_qs = exams_qs.distinct()
        if from_date:
            exams_qs = exams_qs.filter(date__gte=from_date)
        if to_date:
            exams_qs = exams_qs.filter(date__lte=to_date)
        exams_qs = exams_qs.order_by('date')
        labels = []
        avgs = []
        ids = []
        for ex in exams_qs:
            labels.append(ex.title)
            ids.append(ex.id)
            s = AnswerSheet.objects.filter(exam=ex)
            avg = s.aggregate(avg=Avg('total_score'))['avg'] or 0.0
            avgs.append(round(avg,2))
        return JsonResponse({'labels': labels, 'avgs': avgs, 'ids': ids})

    if mode == 'student':
        # quick student recent scores
        user = request.user
        if not hasattr(user, 'student_profile'):
            return JsonResponse({'error': 'forbidden'}, status=403)
        student = user.student_profile
        sheets = AnswerSheet.objects.filter(student=student).order_by('-created_at')[:20]
        labels = [s.exam.title for s in sheets][::-1]
        totals = [s.total_score or 0.0 for s in sheets][::-1]
        return JsonResponse({'labels': labels, 'totals': totals})

    return JsonResponse({'error': 'invalid mode'}, status=400)


@login_required
@require_GET
def generate_report(request):
    """Generate and save a report for teacher or student into analysis_reports/<timestamp>/ and return JSON with paths."""
    mode = request.GET.get('mode', 'teacher')
    exam_id = request.GET.get('exam_id')
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    user = request.user

    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    base_dir = os.path.join('analysis_reports', ts)
    os.makedirs(base_dir, exist_ok=True)

    report = {'generated_at': ts, 'mode': mode}

    if mode == 'teacher':
        if not hasattr(user, 'teacher_profile'):
            return JsonResponse({'error': 'forbidden'}, status=403)
        t = user.teacher_profile
        exams_qs = Exam.objects.filter(subject__teacher=t) | Exam.objects.filter(grader1=t) | Exam.objects.filter(grader2=t) | Exam.objects.filter(grader3=t)
        exams_qs = exams_qs.distinct().order_by('date')
        if from_date:
            exams_qs = exams_qs.filter(date__gte=from_date)
        if to_date:
            exams_qs = exams_qs.filter(date__lte=to_date)

        report['teacher_id'] = t.pk
        report['teacher_name'] = f'{t.first_name} {t.last_name}'
        report['exams'] = []
        for ex in exams_qs:
            sheets = AnswerSheet.objects.filter(exam=ex)
            totals = [s.total_score for s in sheets if s.total_score is not None]
            avg = sum(totals)/len(totals) if totals else 0.0
            exam_entry = {'exam_id': ex.pk, 'title': ex.title, 'date': str(ex.date), 'count': sheets.count(), 'average_total': round(avg,2)}
            # per-question
            qlist = []
            for q in ex.questions.all():
                scores = list(Score.objects.filter(question=q).values_list('value', flat=True))
                nums = [v for v in scores if v is not None]
                qlist.append({'question_id': q.pk, 'topic': q.topic, 'avg': round(sum(nums)/len(nums),2) if nums else None, 'n': len(nums)})
            exam_entry['questions'] = qlist
            report['exams'].append(exam_entry)

        # write JSON
        out_json = os.path.join(base_dir, f'teacher_{t.pk}_report.json')
        with open(out_json, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        # write CSV summary
        csv_path = os.path.join(base_dir, f'teacher_{t.pk}_summary.csv')
        with open(csv_path, 'w', newline='', encoding='utf-8') as cf:
            w = csv.writer(cf)
            w.writerow(['exam_id','title','date','count','average_total'])
            for ex in report['exams']:
                w.writerow([ex['exam_id'], ex['title'], ex['date'], ex['count'], ex['average_total']])

        return JsonResponse({'status': 'ok', 'json': out_json, 'csv': csv_path})

    if mode == 'student':
        # generate per-student report (only allowed for self or admin)
        student_id = request.GET.get('student_id')
        if not student_id:
            return JsonResponse({'error': 'student_id required'}, status=400)
        try:
            student = Student.objects.get(student_id=student_id)
        except Student.DoesNotExist:
            return JsonResponse({'error': 'no_student'}, status=404)
        if not (user.is_superuser or user.is_staff or (hasattr(user,'student_profile') and user.student_profile.student_id==student_id)):
            return JsonResponse({'error': 'forbidden'}, status=403)

        report['student_id'] = student.student_id
        report['student_name'] = f'{student.first_name} {student.last_name}'
        sheets = AnswerSheet.objects.filter(student=student).select_related('exam').order_by('-created_at')
        rows = []
        for s in sheets:
            rows.append({'exam_id': s.exam.pk, 'title': s.exam.title, 'date': str(s.exam.date), 'total_score': s.total_score})
        report['sheets'] = rows

        out_json = os.path.join(base_dir, f'student_{student.student_id}_report.json')
        with open(out_json, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        csv_path = os.path.join(base_dir, f'student_{student.student_id}_summary.csv')
        with open(csv_path, 'w', newline='', encoding='utf-8') as cf:
            w = csv.writer(cf)
            w.writerow(['exam_id','title','date','total_score'])
            for r in rows:
                w.writerow([r['exam_id'], r['title'], r['date'], r['total_score']])

        return JsonResponse({'status':'ok','json': out_json, 'csv': csv_path})

    return JsonResponse({'error': 'invalid mode'}, status=400)


@login_required
def reports_index(request):
    """List available report timestamp folders."""
    base = os.path.join(os.getcwd(), 'analysis_reports')
    items = []
    if not os.path.exists(base):
        return render(request, 'analysis_reports_list.html', {'reports': []})

    all_names = sorted(os.listdir(base), reverse=True)
    user = request.user
    for name in all_names:
        p = os.path.join(base, name)
        if not os.path.isdir(p):
            continue
        # Admins see all
        if user.is_superuser or user.is_staff:
            items.append({'ts': name, 'path': name})
            continue
        # Teachers see reports that include teacher_<id> files
        if hasattr(user, 'teacher_profile') and user.teacher_profile:
            tid = user.teacher_profile.pk
            matched = any(fn.startswith(f'teacher_{tid}_') or f'teacher_{tid}_' in fn for fn in os.listdir(p))
            if matched:
                items.append({'ts': name, 'path': name})
            continue
        # Students see reports that include student_<student_id> files
        if hasattr(user, 'student_profile') and user.student_profile:
            sid = user.student_profile.student_id
            matched = any(fn.startswith(f'student_{sid}_') or f'student_{sid}_' in fn for fn in os.listdir(p))
            if matched:
                items.append({'ts': name, 'path': name})
            continue

    return render(request, 'analysis_reports_list.html', {'reports': items})


@login_required
def report_detail(request, ts):
    base = os.path.join(os.getcwd(), 'analysis_reports', ts)
    if not os.path.exists(base) or not os.path.isdir(base):
        return HttpResponse('Not found', status=404)
    user = request.user
    files = []
    for fn in sorted(os.listdir(base)):
        fp = os.path.join(base, fn)
        if not os.path.isfile(fp):
            continue
        # Authorization: admins see all
        if user.is_superuser or user.is_staff:
            files.append({'name': fn, 'size': os.path.getsize(fp)})
            continue
        # teachers only see files that include their teacher id
        if hasattr(user, 'teacher_profile') and user.teacher_profile:
            tid = user.teacher_profile.pk
            if fn.startswith(f'teacher_{tid}_') or f'teacher_{tid}_' in fn:
                files.append({'name': fn, 'size': os.path.getsize(fp)})
            continue
        # students only see files that include their student id
        if hasattr(user, 'student_profile') and user.student_profile:
            sid = user.student_profile.student_id
            if fn.startswith(f'student_{sid}_') or f'student_{sid}_' in fn:
                files.append({'name': fn, 'size': os.path.getsize(fp)})
            continue

    return render(request, 'analysis_report_detail.html', {'ts': ts, 'files': files})


@login_required
def download_report(request, ts, filename):
    # sanitize
    base = os.path.join(os.getcwd(), 'analysis_reports', ts)
    safe_path = os.path.normpath(os.path.join(base, filename))
    if not safe_path.startswith(os.path.normpath(base)) or not os.path.exists(safe_path):
        return HttpResponse('Not found', status=404)
    # stream file
    resp = FileResponse(open(safe_path, 'rb'))
    resp['Content-Disposition'] = f'attachment; filename="{filename}"'
    return resp


class LocalPasswordChangeView(PasswordChangeView):
    template_name = 'registration/password_change_form.html'
    success_url = reverse_lazy('password_change_done')

    def dispatch(self, request, *args, **kwargs):
        user = request.user
        # allow only admins/staff or teachers to change password here
        if not (user.is_superuser or user.is_staff or hasattr(user, 'teacher_profile')):
            messages.error(request, 'فقط دبیران و مدیران می‌توانند رمز عبور را تغییر دهند.')
            return redirect('exams:exam_list')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        user = self.request.user
        # clear force flags when password changed
        try:
            if hasattr(user, 'student_profile') and user.student_profile:
                sp = user.student_profile
                sp.force_password_change = False
                sp.save(update_fields=['force_password_change'])
            if hasattr(user, 'teacher_profile') and user.teacher_profile:
                tp = user.teacher_profile
                tp.force_password_change = False
                tp.save(update_fields=['force_password_change'])
        except Exception:
            pass
        return response


@login_required
def exam_scan_view(request, exam_id):
    """Render a simple scan page with upload form and current answer sheets."""
    exam = get_object_or_404(Exam, id=exam_id)
    # permission: only admins or teachers related to this exam
    if not check_exam_access(request.user, exam):
        messages.error(request, 'فقط دبیر یا مدیر می‌تواند پاسخبرگ‌ها را اسکن/بارگذاری کند.')
        return redirect('exams:exam_list')
    sheets = AnswerSheet.objects.filter(exam=exam).select_related('student')
    return render(request, 'exam_scan.html', {'exam': exam, 'sheets': sheets})


@login_required
def upload_answer_sheet(request, exam_id):
    """Accepts uploaded image (field 'file'), tries to decode barcode and attach to student answer sheet."""
    if request.method != 'POST':
        return JsonResponse({'status': 'method_not_allowed'}, status=405)

    # ensure the user has permission to upload for this exam
    exam = get_object_or_404(Exam, id=exam_id)
    if not check_exam_access(request.user, exam):
        return JsonResponse({'status': 'forbidden', 'detail': 'شما مجوز بارگذاری پاسخبرگ برای این آزمون را ندارید.'}, status=403)

    files = request.FILES.getlist('file')
    if not files:
        return JsonResponse({'status': 'no_file'}, status=400)

    results = []
    for upload in files:
        try:
            saved_path = default_storage.save(f'scans/{upload.name}', ContentFile(upload.read()))
        except Exception as e:
            results.append({'status': 'save_error', 'error': str(e), 'filename': upload.name})
            continue

        student_id = None
        page_number = None
        if zbar_decode:
            try:
                img_path = default_storage.path(saved_path)
                img = Image.open(img_path)
                decoded = zbar_decode(img)
                if decoded:
                    data = decoded[0].data.decode('utf-8')
                    # expected formats: "12345|p=2" or "12345:2" or "12345-2"
                    import re
                    m = re.match(r"^(?P<sid>\w+)(?:[|:,-]p?=?(?P<page>\d+))?$", data, re.I)
                    if m:
                        student_id = m.group('sid')
                        if m.group('page'):
                            page_number = int(m.group('page'))
                    else:
                        # fallback: digits then non-digit then digits
                        m2 = re.search(r"(?P<sid>\d+).*?(?P<page>\d+)$", data)
                        if m2:
                            student_id = m2.group('sid')
                            page_number = int(m2.group('page'))
                        else:
                            student_id = data
            except Exception:
                student_id = None

        if student_id:
            try:
                student = Student.objects.get(student_id=student_id)
                try:
                    sheet, created = AnswerSheet.objects.get_or_create(exam_id=exam_id, student=student)
                except AnswerSheet.MultipleObjectsReturned:
                    sheets = list(AnswerSheet.objects.filter(exam_id=exam_id, student=student).order_by('created_at'))
                    if sheets:
                        sheet = sheets[0]
                        # remove duplicates
                        for dup in sheets[1:]:
                            try:
                                dup.delete()
                            except Exception:
                                pass
                    else:
                        # fallback: create a fresh one
                        sheet = AnswerSheet.objects.create(exam_id=exam_id, student=student)
                # create or update AnswerPage
                if page_number is None:
                    last = sheet.pages.order_by('-page_number').first()
                    page_number = (last.page_number + 1) if last else 1

                page = sheet.pages.filter(page_number=page_number).first()
                try:
                    # If a page already exists and has an image, do not overwrite silently.
                    # If client included 'replace' in POST, allow replacement.
                    replace = str(request.POST.get('replace', '')).lower() in ('1', 'true', 'yes')
                    if page and page.scanned_image and not replace:
                        # do not overwrite; inform client and remove saved file (avoid orphan)
                        try:
                            default_storage.delete(saved_path)
                        except Exception:
                            pass
                        existing_url = page.scanned_image.url if page.scanned_image else None
                        results.append({'status': 'already_exists', 'student_id': student_id, 'page': page_number, 'existing_file': existing_url, 'filename': upload.name})
                    else:
                        if page:
                            page.scanned_image = saved_path
                            page.save()
                            results.append({'status': 'replaced' if replace else 'attached', 'student_id': student_id, 'page': page_number, 'filename': upload.name})
                        else:
                            page = sheet.pages.create(page_number=page_number, scanned_image=saved_path)
                            results.append({'status': 'attached', 'student_id': student_id, 'page': page_number, 'filename': upload.name})
                except Exception:
                    # fallback: set sheet.scanned_image (legacy)
                    sheet.scanned_image = saved_path
                    sheet.save()
                    results.append({'status': 'attached_legacy', 'student_id': student_id, 'filename': upload.name})
            except Student.DoesNotExist:
                results.append({'status': 'no_student', 'student_id': student_id, 'filename': upload.name})
        else:
            results.append({'status': 'no_barcode', 'path': saved_path, 'filename': upload.name})

    # If only one file was uploaded, return a single object for backward compatibility
    if len(results) == 1:
        return JsonResponse(results[0])
    return JsonResponse({'status': 'multiple', 'results': results})


@csrf_exempt
@login_required
@require_POST
def api_grade_save(request, exam_id, student_id):
    """Accept JSON payload with grader_level and scores list: [{question_id, value}]"""
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception:
        return JsonResponse({'status': 'invalid_json'}, status=400)

    grader_level = int(payload.get('grader_level', 1))
    scores = payload.get('scores', [])

    try:
        student = Student.objects.get(student_id=student_id)
        sheet, _ = AnswerSheet.objects.get_or_create(exam_id=exam_id, student=student)
    except Student.DoesNotExist:
        return JsonResponse({'status': 'no_student'}, status=404)

    # ensure user has access to this exam
    exam = sheet.exam
    if not check_exam_access(request.user, exam):
        return JsonResponse({'status': 'forbidden'}, status=403)

    # Permission: only assigned grader or superuser may save for that grader_level
    exam = sheet.exam
    allowed = False
    if request.user.is_superuser:
        allowed = True
    elif hasattr(request.user, 'teacher_profile'):
        teacher = request.user.teacher_profile
        if grader_level == 1 and exam.grader1_id == teacher.id:
            allowed = True
        if grader_level == 2 and exam.grader2_id == teacher.id:
            allowed = True
        if grader_level == 3 and exam.grader3_id == teacher.id:
            allowed = True
    if not allowed:
        return JsonResponse({'status': 'forbidden'}, status=403)

    for s in scores:
        qid = s.get('question_id')
        val = s.get('value')
        comment = s.get('comment') if isinstance(s, dict) else None
        if qid is None: continue
        try:
            question = Question.objects.get(id=qid)
        except Question.DoesNotExist:
            continue
        sc, created = Score.objects.get_or_create(answer_sheet=sheet, question=question, grader_level=grader_level, defaults={'value': 0.0})
        try:
            sc.value = float(val)
        except Exception:
            sc.value = 0.0
        # save optional comment
        try:
            if comment is not None:
                sc.comment = str(comment)
        except Exception:
            pass
        sc.save()

    return JsonResponse({'status': 'ok'})


# ==========================================
# 10. STUB ACTIONS (PLACEHOLDERS FOR TEMPLATES)
# ==========================================

@login_required
def delete_all_teachers_view(request):
    if request.method == "POST":
        Teacher.objects.all().delete()
        messages.success(request, "همه دبیران حذف شدند.")
        return redirect('exams:teacher_list')
    return redirect('exams:teacher_list')


@login_required
def delete_all_students_view(request):
    if request.method == 'POST':
        messages.info(request, 'عملیات حذف همهٔ دانش‌آموزان موقتا غیرفعال است.')
    return redirect('exams:student_list')


@login_required
@user_passes_test(lambda u: u.is_superuser or u.is_staff)
def delete_teacher_view(request, pk):
    teacher = get_object_or_404(Teacher, pk=pk)
    if request.method == 'POST':
        teacher.delete()
        messages.success(request, 'دبیر حذف شد.')
        return redirect('exams:teacher_list')
    return render(request, 'teacher_confirm_delete.html', {'object': teacher})


@login_required
@user_passes_test(lambda u: u.is_superuser or u.is_staff)
def edit_teacher_view(request, pk):
    teacher = get_object_or_404(Teacher, pk=pk)
    if request.method == 'POST':
        form = TeacherForm(request.POST, instance=teacher)
        if form.is_valid():
            form.save()
            messages.success(request, 'اطلاعات دبیر ویرایش شد.')
            return redirect('exams:teacher_list')
    else:
        form = TeacherForm(instance=teacher)
    return render(request, 'teacher_form.html', {'form': form, 'title': 'ویرایش دبیر'})


@login_required
@user_passes_test(lambda u: u.is_superuser or u.is_staff)
def delete_student_view(request, student_id):
    student = get_object_or_404(Student, student_id=student_id)
    if request.method == 'POST':
        student.delete()
        messages.success(request, 'دانش‌آموز حذف شد.')
        return redirect('exams:student_list')
    return render(request, 'student_confirm_delete.html', {'object': student})


@login_required
@user_passes_test(lambda u: u.is_superuser or u.is_staff)
def edit_student_view(request, student_id):
    student = get_object_or_404(Student, student_id=student_id)
    if request.method == 'POST':
        form = StudentForm(request.POST, instance=student)
        if form.is_valid():
            form.save()
            messages.success(request, 'اطلاعات دانش‌آموز ویرایش شد.')
            return redirect('exams:student_list')
    else:
        form = StudentForm(instance=student)
    return render(request, 'student_form.html', {'form': form, 'title': 'ویرایش دانش‌آموز'})


@login_required
def change_teacher_password(request, pk):
    teacher = get_object_or_404(Teacher, pk=pk)
    if not (request.user.is_superuser or request.user.is_staff):
        messages.error(request, 'فقط ادمین می‌تواند رمز دبیر را تغییر دهد.')
        return redirect('exams:teacher_list')

    if not teacher.user:
        messages.error(request, 'کاربر مرتبط برای این دبیر وجود ندارد.')
        return redirect('exams:teacher_list')

    if request.method == 'POST':
        pwd = request.POST.get('password')
        pwd2 = request.POST.get('password2')
        if not pwd or pwd != pwd2:
            messages.error(request, 'رمزها نامطابق یا خالی است.')
            return redirect('exams:teacher_list')
        teacher.user.set_password(pwd)
        teacher.user.save()
        messages.success(request, 'رمز عبور با موفقیت تغییر کرد.')
        return redirect('exams:teacher_list')

    # For GET, redirect back (UI should POST via modal/form)
    return redirect('exams:teacher_list')


@login_required
def change_student_password(request, student_id):
    try:
        student = Student.objects.get(student_id=student_id)
    except Student.DoesNotExist:
        messages.error(request, 'دانش‌آموز یافت نشد.')
        return redirect('exams:student_list')

    # Only admins/staff can change student passwords here
    if not (request.user.is_superuser or request.user.is_staff):
        messages.error(request, 'فقط ادمین می‌تواند رمز دانش‌آموزان را تغییر دهد.')
        return redirect('exams:student_list')

    # If no linked user, cannot change password here
    if not hasattr(student, 'user') or student.user is None:
        messages.error(request, 'کاربر مرتبط برای این دانش‌آموز وجود ندارد.')
        return redirect('exams:student_list')

    if request.method == 'POST':
        pwd = request.POST.get('password')
        pwd2 = request.POST.get('password2')
        if not pwd or pwd != pwd2:
            messages.error(request, 'رمزها نامطابق یا خالی است.')
            return redirect('exams:student_list')
        student.user.set_password(pwd)
        student.user.save()
        messages.success(request, 'رمز عبور با موفقیت تغییر کرد.')
        return redirect('exams:student_list')

    return redirect('exams:student_list')


@login_required
def import_students_ui_view(request):
    return import_students_view(request)


@login_required
def import_questions_view(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id)
    # permission: only admins or teachers related to the exam
    if not check_exam_access(request.user, exam):
        messages.error(request, 'شما مجوز ایمپورت سوالات برای این آزمون را ندارید.')
        return redirect('exams:exam_list')
    if request.method == 'POST':
        form = ExcelUploadForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                df = pd.read_excel(request.FILES['file'])
                # normalize column names
                cols = {c.strip(): c for c in df.columns}
                # possible column keys
                def get_col(df, keys):
                    for k in keys:
                        for c in df.columns:
                            if k in str(c).lower():
                                return c
                    return None

                topic_col = get_col(df, ['topic', 'mabhas', 'مبحث', 'عنوان'])
                score_col = get_col(df, ['score', 'بارم', 'نمره'])
                lines_col = get_col(df, ['answer_lines', 'lines', 'تعداد', 'خط'])

                created = 0
                updated = 0
                for _, row in df.iterrows():
                    topic = str(row.get(topic_col, '')).strip()
                    if not topic:
                        continue
                    try:
                        score = float(row.get(score_col, 1)) if score_col else 1.0
                    except Exception:
                        score = 1.0
                    try:
                        lines = int(row.get(lines_col, 3)) if lines_col else 3
                    except Exception:
                        lines = 3

                    q = Question.objects.filter(exam=exam, topic__iexact=topic).first()
                    if q:
                        q.score = score
                        q.answer_lines = lines
                        q.save()
                        updated += 1
                    else:
                        Question.objects.create(exam=exam, topic=topic, score=score, answer_lines=lines)
                        created += 1

                messages.success(request, f'ایمپورت انجام شد. {created} سوال جدید، {updated} سوال به‌روزرسانی شد.')
                return redirect('exams:exam_detail', exam_id=exam_id)
            except Exception as e:
                messages.error(request, f'خطا در پردازش فایل: {e}')
    else:
        form = ExcelUploadForm()
    return render(request, 'import_form.html', {'form': form, 'title': f'ایمپورت سوالات برای {exam.title}'})


@login_required
def grade_detail(request, exam_id, student_id):
    try:
        student = Student.objects.get(student_id=student_id)
        sheet = AnswerSheet.objects.filter(exam_id=exam_id, student=student).first()
        if sheet:
            # ensure access
            if not check_exam_access(request.user, sheet.exam):
                messages.error(request, 'شما مجوز مشاهدهٔ این صفحه را ندارید.')
                return redirect('exams:exam_list')
            return redirect('exams:grade_student', answer_sheet_id=sheet.id)
        else:
            messages.error(request, 'پاسخ‌برگی برای این دانش‌آموز یافت نشد.')
    except Student.DoesNotExist:
        messages.error(request, 'دانش‌آموز یافت نشد.')
    return redirect('exams:grade_exam', exam_id=exam_id)


@login_required
def export_grades_excel(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id)
    # permission: only admins or teachers related to this exam
    if not check_exam_access(request.user, exam):
        messages.error(request, 'شما مجوز صادرات نمرات این آزمون را ندارید.')
        return redirect('exams:exam_list')
    questions = list(exam.questions.all().order_by('id'))

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Grades_{exam.id}"

    # Header
    headers = ['نام', 'نام خانوادگی', 'کد دانش‌آموزی', 'کلاس']
    for i, q in enumerate(questions, start=1):
        headers += [f'سوال {i} (مصحح1)', f'سوال {i} (مصحح2)', f'سوال {i} (مصحح3)']
    headers += ['مجموع مصحح1', 'مجموع مصحح2', 'مجموع مصحح3']

    ws.append(headers)

    sheets = AnswerSheet.objects.filter(exam=exam).select_related('student')
    for sheet in sheets:
        row = [sheet.student.first_name, sheet.student.last_name, sheet.student.student_id, sheet.student.classroom.name if sheet.student.classroom else '']
        totals = {1: 0.0, 2: 0.0, 3: 0.0}
        for q in questions:
            for level in (1,2,3):
                sc = Score.objects.filter(answer_sheet=sheet, question=q, grader_level=level).first()
                val = sc.value if sc else ''
                row.append(val)
                if sc and isinstance(val, (int, float)):
                    totals[level] += float(val)
        row += [totals[1], totals[2], totals[3]]
        ws.append(row)

    # Adjust column widths
    for col in ws.columns:
        max_length = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        ws.column_dimensions[col_letter].width = min(40, max_length + 2)

    # Prepare response
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    filename = f"grades_exam_{exam.id}.xlsx"
    response = HttpResponse(output.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@login_required
def reconcile_sheet_view(request, answer_sheet_id):
    """Admin/staff reconciliation: show grader1/2/3 scores side-by-side and allow setting final scores (grader_level=0)."""
    if not (request.user.is_superuser or request.user.is_staff):
        messages.error(request, 'دسترسی غیرمجاز')
        return redirect('exams:exam_list')

    sheet = get_object_or_404(AnswerSheet, id=answer_sheet_id)
    exam = sheet.exam
    questions = list(exam.questions.all().order_by('id'))

    # load existing scores per grader and final
    rows = []
    for q in questions:
        s1 = Score.objects.filter(answer_sheet=sheet, question=q, grader_level=1).first()
        s2 = Score.objects.filter(answer_sheet=sheet, question=q, grader_level=2).first()
        s3 = Score.objects.filter(answer_sheet=sheet, question=q, grader_level=3).first()
        sf = Score.objects.filter(answer_sheet=sheet, question=q, grader_level=0).first()
        rows.append({'question': q, 's1': s1.value if s1 else '', 's2': s2.value if s2 else '', 's3': s3.value if s3 else '', 'final': sf.value if sf else ''})

    if request.method == 'POST':
        # process final scores
        try:
            for q in questions:
                key = f'final_{q.id}'
                val = request.POST.get(key, '')
                if val == '':
                    # skip empty
                    continue
                try:
                    fv = float(val)
                except Exception:
                    fv = 0.0
                sc, created = Score.objects.get_or_create(answer_sheet=sheet, question=q, grader_level=0, defaults={'value': fv})
                if not created:
                    # log old value
                    old = sc.value
                    if old != fv:
                        from .models import ReconcileLog
                        ReconcileLog.objects.create(answer_sheet=sheet, question=q, user=request.user if request.user.is_authenticated else None, old_value=old, new_value=fv)
                    sc.value = fv
                    sc.save()
                else:
                    # created new final score, log creation
                    from .models import ReconcileLog
                    ReconcileLog.objects.create(answer_sheet=sheet, question=q, user=request.user if request.user.is_authenticated else None, old_value=None, new_value=fv)

            # compute final total from grader_level=0 if present else keep existing
            total = Score.objects.filter(answer_sheet=sheet, grader_level=0).aggregate(total=Sum('value'))['total'] or 0.0
            if total:
                sheet.total_score = float(total)
                sheet.graded = True
                sheet.save()

            messages.success(request, 'نمرات نهایی ذخیره شد.')
            return redirect('exams:reconcile_sheet', answer_sheet_id=answer_sheet_id)
        except Exception as e:
            messages.error(request, f'خطا: {e}')

    return render(request, 'reconcile_form.html', {'sheet': sheet, 'exam': exam, 'rows': rows})


@login_required
def reconcile_logs_view(request):
    if not (request.user.is_superuser or request.user.is_staff):
        messages.error(request, 'دسترسی غیرمجاز')
        return redirect('exams:dashboard')

    from .models import ReconcileLog
    qs = ReconcileLog.objects.select_related('answer_sheet', 'question', 'user').order_by('-created_at')
    # simple pagination
    page = int(request.GET.get('page', '1'))
    per = 40
    start = (page-1)*per
    end = start + per
    items = list(qs[start:end])
    return render(request, 'reconcile_logs.html', {'items': items, 'page': page})

# ==========================================
# 11. CUSTOM LOGOUT VIEW
# ==========================================

from django.contrib.auth import logout
from django.shortcuts import redirect

def custom_logout(request):
    """
    Custom logout view that logs out the user and redirects to login page.
    """
    logout(request)
    return redirect('/login/')