# exams/views.py

# ==========================================
# 1. IMPORTS
# ==========================================
import io
import os
import pandas as pd
import jdatetime
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import TemplateView, ListView, DetailView, View, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.contrib.auth import get_user_model, logout
from django.contrib.auth.forms import SetPasswordForm
from django.http import HttpResponse, JsonResponse
from django.db.models import Sum
from django.conf import settings
from django.urls import reverse_lazy

from django.views.generic import CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from .forms import ClassroomForm, SubjectForm # اطمینان از ایمپورت فرم‌ها   

# REST Framework
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser

# Image & Barcode Processing
from PIL import Image, ImageOps, ImageEnhance
from pyzbar.pyzbar import decode, ZBarSymbol
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.graphics.barcode import code128
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import arabic_reshaper
from bidi.algorithm import get_display

# Local Imports
from .models import Teacher, Student, Classroom, Exam, Question, AnswerSheet, Score, Subject
from .forms import ExcelUploadForm, StudentForm, TeacherForm, ClassroomForm, SubjectForm
from .serializers import AnswerSheetSerializer

User = get_user_model()

# ==========================================
# 0. PDF GENERATION UTILS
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

def local_generate_exam_pdf(exam, students, questions):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    margin = 10 * mm

    try:
        # فرض بر این است که فایل فونت در روت پروژه یا پوشه استاتیک است
        font_path = os.path.join(settings.BASE_DIR, 'Vazir.ttf') # مسیر حدودی
        if os.path.exists(font_path):
             pdfmetrics.registerFont(TTFont('Vazir', font_path))
             font_name = 'Vazir'
        else:
             font_name = 'Helvetica'
    except:
        font_name = 'Helvetica'

    if not students:
        class Dummy:
            first_name="تست"; last_name="تست"; student_id="000000"; classroom=exam.classroom
        students = [Dummy()]

    def draw_header(canvas_obj, student_obj, page_num=1):
        header_h = 35 * mm
        top_y = height - margin
        canvas_obj.setLineWidth(1)
        canvas_obj.rect(margin, top_y - header_h, width - 2*margin, header_h)
        canvas_obj.setFont(font_name, 11)

        r_x = width - margin - 5*mm
        canvas_obj.drawRightString(r_x, top_y - 8*mm, reshape_farsi(f"نام: {student_obj.first_name} {student_obj.last_name}"))
        canvas_obj.drawRightString(r_x, top_y - 16*mm, reshape_farsi(f"کلاس: {student_obj.classroom.name if student_obj.classroom else '-'}"))
        canvas_obj.drawRightString(r_x, top_y - 24*mm, reshape_farsi(f"شماره: {student_obj.student_id}"))

        l_x = margin + 5*mm
        canvas_obj.drawString(l_x, top_y - 8*mm, reshape_farsi(f"تاریخ: {get_shamsi_date(exam.date)}"))
        canvas_obj.drawString(l_x, top_y - 16*mm, reshape_farsi(f"آزمون: {exam.title}"))

        barcode_val = str(student_obj.student_id)
        if not barcode_val or barcode_val == "None": barcode_val = "000000"
        
        bc = code128.Code128(barcode_val, barWidth=1.7, barHeight=15*mm)
        bc_w = bc.width
        center_x = width / 2
        bc_x = center_x - (bc_w / 2)
        bc_y = top_y - header_h + 5*mm

        canvas_obj.setFillColorRGB(1, 1, 1)
        canvas_obj.setStrokeColorRGB(1, 1, 1)
        canvas_obj.rect(bc_x - 10, bc_y - 5, bc_w + 20, 20*mm, fill=1, stroke=1)

        canvas_obj.setFillColorRGB(0, 0, 0)
        canvas_obj.setStrokeColorRGB(0, 0, 0)
        try:
            bc.drawOn(canvas_obj, bc_x, bc_y)
            canvas_obj.setFont("Helvetica", 9)
            canvas_obj.drawCentredString(center_x, bc_y - 3*mm, barcode_val)
        except: pass

        return top_y - header_h - 5*mm

    for student in students:
        current_y = draw_header(c, student, page_num=1)
        c.setFont(font_name, 11)
        c.setFillColorRGB(0, 0, 0)
        page_counter = 1

        for idx, q in enumerate(questions, 1):
            needed_space = (q.answer_lines * 10 * mm) + 15 * mm
            if current_y - needed_space < margin:
                c.showPage()
                page_counter += 1
                current_y = draw_header(c, student, page_num=page_counter)
                c.setFont(font_name, 11)
                c.setFillColorRGB(0, 0, 0)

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
    return buffer

# ==========================================
# 1. CORE VIEWS
# ==========================================

class DashboardHomeView(LoginRequiredMixin, TemplateView):
    template_name = 'dashboard.html'
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['student_count'] = Student.objects.count()
        ctx['teacher_count'] = Teacher.objects.count()
        ctx['exam_count'] = Exam.objects.count()
        ctx['subject_count'] = Subject.objects.count()
        ctx['classroom_count'] = Classroom.objects.count()
        return ctx

def logout_view(request):
    logout(request)
    return redirect('login')

# ==========================================
# 2. CLASSROOM MANAGEMENT (NEW)
# ==========================================

class ClassroomListView(LoginRequiredMixin, ListView):
    model = Classroom
    template_name = 'classroom_list.html'
    context_object_name = 'classrooms'
    ordering = ['name']

class ClassroomCreateView(LoginRequiredMixin, CreateView):
    model = Classroom
    form_class = ClassroomForm
    template_name = 'classroom_form.html'
    success_url = reverse_lazy('classroom-list')

    def form_valid(self, form):
        messages.success(self.request, 'کلاس با موفقیت ایجاد شد.')
        return super().form_valid(form)

class ClassroomUpdateView(LoginRequiredMixin, UpdateView):
    model = Classroom
    form_class = ClassroomForm
    template_name = 'classroom_form.html'
    success_url = reverse_lazy('classroom-list')

    def form_valid(self, form):
        messages.success(self.request, 'نام کلاس ویرایش شد.')
        return super().form_valid(form)

class ClassroomDeleteView(LoginRequiredMixin, DeleteView):
    model = Classroom
    template_name = 'classroom_confirm_delete.html'
    success_url = reverse_lazy('classroom-list')

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'کلاس حذف شد.')
        return super().delete(request, *args, **kwargs)

# ==========================================
# 3. SUBJECT MANAGEMENT (UPDATED)
# ==========================================

class SubjectListView(LoginRequiredMixin, ListView):
    model = Subject
    template_name = 'subject_list.html'
    context_object_name = 'subjects'
    
    def get_queryset(self):
        qs = Subject.objects.select_related('classroom', 'teacher', 'grader_second', 'grader_third').all()
        if self.request.GET.get('class_id'):
            qs = qs.filter(classroom_id=self.request.GET.get('class_id'))
        return qs

class SubjectCreateView(LoginRequiredMixin, CreateView):
    model = Subject
    form_class = SubjectForm
    template_name = 'subject_form.html'
    success_url = reverse_lazy('subject-list')

    def form_valid(self, form):
        messages.success(self.request, 'درس جدید با موفقیت تعریف شد.')
        return super().form_valid(form)

class SubjectUpdateView(LoginRequiredMixin, UpdateView):
    model = Subject
    form_class = SubjectForm
    template_name = 'subject_form.html'
    success_url = reverse_lazy('subject-list')

    def form_valid(self, form):
        messages.success(self.request, 'مشخصات درس و مصححین به‌روزرسانی شد.')
        return super().form_valid(form)

class SubjectDeleteView(LoginRequiredMixin, DeleteView):
    model = Subject
    template_name = 'subject_confirm_delete.html'
    success_url = reverse_lazy('subject-list')

# ==========================================
# 4. EXAM & TEACHER & STUDENT VIEWS
# ==========================================

class TeacherListView(LoginRequiredMixin, ListView):
    model = Teacher
    template_name = 'teacher_list.html'
    context_object_name = 'teachers'

class StudentListView(LoginRequiredMixin, ListView):
    model = Student
    template_name = 'student_list.html'
    context_object_name = 'students'
    ordering = ['classroom', 'last_name']

class ExamListView(LoginRequiredMixin, ListView):
    model = Exam
    template_name = 'exam_list.html'
    context_object_name = 'exams'
    ordering = ['-date']

class ExamDetailView(LoginRequiredMixin, DetailView):
    model = Exam
    template_name = 'exam_detail.html'
    context_object_name = 'exam'
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['answer_sheets'] = AnswerSheet.objects.filter(exam=self.object)
        return ctx

# --- Actions: Create/Edit/Delete ---

def create_exam_view(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        subject_id = request.POST.get('subject')
        date_str = request.POST.get('date')
        if title and subject_id:
            try:
                sub = get_object_or_404(Subject, pk=subject_id)
                # آزمون به صورت خودکار ویژگی‌های درس (کلاس و معلم) را به ارث می‌برد
                exam = Exam.objects.create(title=title, subject=sub, classroom=sub.classroom, teacher=sub.teacher, date=date_str)
                messages.success(request, 'آزمون ایجاد شد.')
                return redirect('exam-detail', pk=exam.id)
            except Exception as e: messages.error(request, str(e))
    # نمایش دروسی که کلاس دارند
    subjects = Subject.objects.select_related('classroom').all()
    return render(request, 'exam_create.html', {'subjects': subjects})

# --- Imports ---

def import_teachers_view(request):
    if request.method == 'POST':
        form = ExcelUploadForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                df = pd.read_excel(request.FILES['file'])
                df.columns = [str(c).replace('ی','ی').replace('ک','ک').strip() for c in df.columns]
                c=0
                for _, row in df.iterrows():
                    p_code = str(row.get('کد پرسنلی', '')).strip() or str(row.get('username', '')).strip()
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
                return redirect('teacher-list')
            except Exception as e: messages.error(request, str(e))
    return render(request, 'import_form.html', {'form': ExcelUploadForm(), 'title': 'ایمپورت دبیران'})

def import_students_ui_view(request):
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
                return redirect('student-list')
            except Exception as e: messages.error(request, str(e))
    return render(request, 'import_form.html', {'form': ExcelUploadForm(), 'title': 'ایمپورت دانش‌آموزان'})

def import_questions_view(request, exam_id):
    exam = get_object_or_404(Exam, pk=exam_id)
    if request.method == 'POST':
        form = ExcelUploadForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                df = pd.read_excel(request.FILES['file'])
                df.columns = [str(c).replace('ی','ی').replace('ک','ک').strip() for c in df.columns]
                col_topic = next((c for c in df.columns if 'مبحث' in c), None)
                col_score = next((c for c in df.columns if 'بارم' in c), None)
                col_lines = next((c for c in df.columns if 'خط' in c or 'سطر' in c), None)

                if not col_topic: raise Exception("ستون مبحث یافت نشد")
                created_count = 0
                updated_count = 0
                for _, row in df.iterrows():
                    topic = str(row[col_topic]).strip()
                    if not topic or topic.lower() == 'nan': continue
                    try: sc = float(row[col_score]) if col_score else 1.0
                    except: sc = 1.0
                    try: lines = int(float(row[col_lines])) if col_lines else 3
                    except: lines = 3
                    
                    obj, created = Question.objects.update_or_create(
                        exam=exam, topic=topic, 
                        defaults={'score': sc, 'answer_lines': lines}
                    )
                    if created: created_count += 1
                    else: updated_count += 1
                messages.success(request, f'{created_count} سوال جدید و {updated_count} سوال بروزرسانی شد.')
                return redirect('exam-detail', pk=exam.id)
            except Exception as e: messages.error(request, str(e))
    return render(request, 'import_form.html', {'form': ExcelUploadForm(), 'title': 'ایمپورت سوالات'})

# --- Delete & Edit Users ---

def delete_all_students_view(request):
    if request.user.is_superuser:
        Student.objects.all().delete()
        messages.success(request, 'تمام دانش‌آموزان حذف شدند.')
    return redirect('student-list')

def delete_student_view(request, student_id):
    get_object_or_404(Student, student_id=student_id).delete()
    messages.success(request, 'دانش‌آموز حذف شد.')
    return redirect('student-list')

def edit_student_view(request, student_id):
    s = get_object_or_404(Student, student_id=student_id)
    if request.method == 'POST':
        form = StudentForm(request.POST, instance=s)
        if form.is_valid():
            form.save()
            messages.success(request, 'ویرایش شد.')
            return redirect('student-list')
    else: form = StudentForm(instance=s)
    return render(request, 'user_edit_form.html', {'form': form, 'title': 'ویرایش دانش‌آموز'})

def delete_all_teachers_view(request):
    if request.user.is_superuser:
        Teacher.objects.all().delete()
        messages.success(request, 'تمام دبیران حذف شدند.')
    return redirect('teacher-list')

def delete_teacher_view(request, pk):
    get_object_or_404(Teacher, pk=pk).delete()
    messages.success(request, 'دبیر حذف شد.')
    return redirect('teacher-list')

def edit_teacher_view(request, pk):
    t = get_object_or_404(Teacher, pk=pk)
    if request.method == 'POST':
        form = TeacherForm(request.POST, instance=t)
        if form.is_valid():
            form.save()
            messages.success(request, 'ویرایش شد.')
            return redirect('teacher-list')
    else: form = TeacherForm(instance=t)
    return render(request, 'user_edit_form.html', {'form': form, 'title': 'ویرایش دبیر'})

def change_user_password_view(request, pk=None, student_id=None, user_type='teacher'):
    target = None
    if user_type == 'teacher':
        target = get_object_or_404(Teacher, pk=pk).user
    elif user_type == 'student':
        s = get_object_or_404(Student, student_id=student_id)
        target = User.objects.filter(username=s.student_id).first()
    if not target: return redirect('dashboard-home')
    if request.method == 'POST':
        form = SetPasswordForm(user=target, data=request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'رمز تغییر کرد.')
            return redirect('teacher-list' if user_type == 'teacher' else 'student-list')
    else: form = SetPasswordForm(user=target)
    return render(request, 'change_password_form.html', {'form': form})

# ==========================================
# 5. GRADING & SCAN VIEWS
# ==========================================

class ExamScanView(LoginRequiredMixin, DetailView):
    model = Exam
    template_name = 'exam_scan.html'
    context_object_name = 'exam'

class ExamGradingListView(LoginRequiredMixin, DetailView):
    model = Exam
    template_name = 'exam_grading_list.html'
    context_object_name = 'exam'
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        exam = self.object
        students = exam.classroom.students.all().order_by('last_name') if exam.classroom else []
        res = []
        for s in students:
            sheets = AnswerSheet.objects.filter(exam=exam, student=s)
            has = sheets.exists()
            # محاسبه مجموع فعلا بر اساس متد پیش‌فرض (سطح ۱)
            score = 0
            if has:
                # اینجا فقط نمرات سطح ۱ نمایش داده می‌شود (برای سادگی لیست)
                # در فازهای بعد می‌توانیم ستون وضعیت تصحیح مصحح ۱، ۲ و ۳ را اضافه کنیم
                scores = Score.objects.filter(answer_sheet__in=sheets, grader_level=1)
                score = scores.aggregate(s=Sum('value'))['s'] or 0

            status_txt = 'pending'
            if has:
                if Score.objects.filter(answer_sheet__in=sheets).exists(): status_txt = 'graded'
                else: status_txt = 'uploaded'

            res.append({'student': s, 'score': score, 'status': status_txt, 'has_sheet': has})
        ctx['grading_list'] = res
        return ctx

class ExamGradingDetailView(LoginRequiredMixin, View):
    def get(self, request, pk, student_id):
        exam = get_object_or_404(Exam, pk=pk)
        student = get_object_or_404(Student, student_id=student_id)
        sheets = AnswerSheet.objects.filter(exam=exam, student=student).order_by('id')
        questions = Question.objects.filter(exam=exam).order_by('id')

        # دریافت نمرات: فعلاً همه نمرات را می‌گیریم ولی در قالب فقط سطح ۱ را نشان می‌دهیم
        # در فاز ۳ اینجا فیلتر می‌کنیم: if user == grader2 -> filter(level=2)
        existing_scores = Score.objects.filter(answer_sheet__in=sheets, grader_level=1)
        sm = {s.question.id: s.value for s in existing_scores}

        q_data = [{'obj': q, 'grade': sm.get(q.id, '')} for q in questions]

        return render(request, 'exam_grade_form.html', {
            'exam': exam,
            'student': student,
            'sheets': sheets,
            'questions_data': q_data
        })

# ==========================================
# 6. API VIEWs
# ==========================================

class GenerateExamPDFView(APIView):
    def get(self, request, exam_id):
        exam = get_object_or_404(Exam, pk=exam_id)
        questions = Question.objects.filter(exam=exam)
        students = exam.classroom.students.all().order_by('last_name') if exam.classroom else []
        buffer = local_generate_exam_pdf(exam, students, questions)
        response = HttpResponse(content_type='application/pdf')
        filename = f"Exam_{exam.id}_All_Students.pdf"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response.write(buffer.getvalue())
        return response

class UploadAnswerSheetView(APIView):
    parser_classes = (MultiPartParser, FormParser)
    def post(self, request, exam_id):
        if 'image' not in request.data: return Response({'error': 'No image provided'}, status=400)
        exam = get_object_or_404(Exam, pk=exam_id)
        try:
            uploaded_file = request.data['image']
            img = Image.open(uploaded_file)
            gray = ImageOps.grayscale(img)
            enhancer = ImageEnhance.Contrast(gray)
            gray = enhancer.enhance(2.0)
            bw_img = gray.point(lambda x: 0 if x < 128 else 255, '1')
            processed_img = ImageOps.expand(bw_img, border=50, fill='white')

            def try_decode(image_to_scan):
                decoded = decode(image_to_scan)
                return next((d.data.decode('utf-8') for d in decoded if d.data.decode('utf-8').isdigit()), None)

            sid = try_decode(processed_img)
            if not sid:
                for angle in [90, 180, 270]:
                    rotated = processed_img.rotate(angle, expand=True)
                    sid = try_decode(rotated)
                    if sid: break

            if not sid:
                return Response({'error': 'بارکد خوانده نشد.', 'manual_entry_required': True}, status=400)

            stu = Student.objects.filter(student_id=sid).first()
            if not stu: return Response({'error': f'دانش‌آموز {sid} یافت نشد.'}, status=404)
            if stu.classroom != exam.classroom: return Response({'error': 'کلاس نامعتبر.'}, status=403)

            sheet = AnswerSheet.objects.create(exam=exam, student=stu)
            fname = f"{exam.id}_{stu.student_id}_{sheet.id}.jpg"
            uploaded_file.seek(0)
            sheet.scanned_image.save(fname, uploaded_file)
            sheet.save()
            return Response({'message': 'OK', 'student_name': f"{stu.first_name} {stu.last_name}", 'sheet_id': sheet.id}, status=201)
        except Exception as e:
            return Response({'error': str(e)}, status=500)

class GradeAnswerSheetView(APIView):
    def post(self, request, exam_id, student_id):
        exam = get_object_or_404(Exam, pk=exam_id)
        student = get_object_or_404(Student, student_id=student_id)
        answer_sheet = AnswerSheet.objects.filter(exam=exam, student=student).first()
        if not answer_sheet: return Response({"error": "Sheet not found"}, status=404)

        scores_data = request.data.get('scores', [])
        # در فاز ۱ فرض بر این است که API فعلاً نمرات سطح ۱ را ثبت می‌کند
        current_grader_level = 1 

        for item in scores_data:
            q_id = item.get('question_id')
            val = item.get('value')
            if q_id and val is not None:
                try:
                    question = Question.objects.get(pk=q_id, exam=exam)
                    Score.objects.update_or_create(
                        answer_sheet=answer_sheet,
                        question=question,
                        grader_level=current_grader_level, # ثبت سطح مصحح
                        defaults={'value': float(val)}
                    )
                except: pass
        
        # فقط اگر مصحح اصلی است توتال آپدیت شود (لاجیک در مدل Score هم هست اما اینجا هم جهت اطمینان)
        if current_grader_level == 1:
            answer_sheet.update_total_score()
            
        return Response({"message": "Saved", "total_score": answer_sheet.total_score}, status=200)

class ExportGradesView(APIView):
    def get(self, request, exam_id):
        exam = get_object_or_404(Exam, pk=exam_id)
        answer_sheets = AnswerSheet.objects.filter(exam=exam)
        questions = Question.objects.filter(exam=exam).order_by('id')

        data = []
        for sheet in answer_sheets:
            # فعلاً خروجی اکسل نمرات سطح ۱ را نشان می‌دهد
            scores = sheet.scores.filter(grader_level=1)
            scores_map = {s.question.id: s.value for s in scores}
            
            row = {
                'نام': sheet.student.first_name,
                'نام خانوادگی': sheet.student.last_name,
                'شماره دانشجویی': sheet.student.student_id
            }
            for idx, q in enumerate(questions, 1):
                row[f"سوال {idx}"] = scores_map.get(q.id, 0)
            
            row['نمره کل'] = sheet.total_score
            data.append(row)

        df = pd.DataFrame(data)
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Grades')

        buffer.seek(0)
        resp = HttpResponse(buffer.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        resp['Content-Disposition'] = f'attachment; filename="Grades_{exam_id}.xlsx"'
        return resp
# ==========================================
# مدیریت کلاس‌ها (Classroom CRUD)
# ==========================================

class ClassroomListView(ListView):
    model = Classroom
    template_name = 'classroom_list.html'
    context_object_name = 'classrooms'

class ClassroomCreateView(CreateView):
    model = Classroom
    form_class = ClassroomForm
    template_name = 'classroom_form.html'
    success_url = reverse_lazy('classroom-list')

class ClassroomUpdateView(UpdateView):
    model = Classroom
    form_class = ClassroomForm
    template_name = 'classroom_form.html'
    success_url = reverse_lazy('classroom-list')

class ClassroomDeleteView(DeleteView):
    model = Classroom
    template_name = 'classroom_confirm_delete.html'
    success_url = reverse_lazy('classroom-list')

# ==========================================
# تکمیل مدیریت دروس (Subject CRUD)
# ==========================================
# نکته: SubjectListView و create_subject_view احتمالا در کدهای قبلی شما هستند.
# ما فقط بخش ویرایش و حذف را اضافه می‌کنیم.

class SubjectUpdateView(UpdateView):
    model = Subject
    form_class = SubjectForm
    template_name = 'subject_form.html'
    success_url = reverse_lazy('subject-list')

class SubjectDeleteView(DeleteView):
    model = Subject
    template_name = 'subject_confirm_delete.html'
    success_url = reverse_lazy('subject-list')