# exams/urls.py

from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView
from . import views

urlpatterns = [
    # =======================================
    # 0. مسیر ریشه (هدایت به داشبورد)
    # =======================================
    path('', RedirectView.as_view(url='dashboard/'), name='home'),

    # =======================================
    # 1. داشبورد و احراز هویت
    # =======================================
    path('dashboard/', views.DashboardHomeView.as_view(), name='dashboard-home'),
    path('logout/', views.logout_view, name='logout'),

    # =======================================
    # 2. لیست‌ها (Lists)
    # =======================================
    path('teachers/', views.TeacherListView.as_view(), name='teacher-list'),
    path('students/', views.StudentListView.as_view(), name='student-list'),
    path('subjects/', views.SubjectListView.as_view(), name='subject-list'),

    # لیست آزمون‌ها (با نام‌های جایگزین برای اطمینان)
    path('exams/', views.ExamListView.as_view(), name='exam-list'),
    path('exams/ui-list/', views.ExamListView.as_view(), name='ui-exam-list'),

    # =======================================
    # 3. مدیریت دانش‌آموزان
    # =======================================
    path('students/import/', views.import_students_ui_view, name='import-students'),
    path('students/delete-all/', views.delete_all_students_view, name='delete-all-students'),
    path('students/<str:student_id>/delete/', views.delete_student_view, name='delete-student'),
    path('students/<str:student_id>/edit/', views.edit_student_view, name='edit-student'),
    path('students/<str:student_id>/password/', views.change_user_password_view, {'user_type': 'student'}, name='change-student-password'),

    # =======================================
    # 4. مدیریت دبیران
    # =======================================
    path('teachers/import/', views.import_teachers_view, name='import-teachers'),
    path('teachers/delete-all/', views.delete_all_teachers_view, name='delete-all-teachers'),
    path('teachers/<int:pk>/delete/', views.delete_teacher_view, name='delete-teacher'),
    path('teachers/<int:pk>/edit/', views.edit_teacher_view, name='edit-teacher'),
    path('teachers/<int:pk>/password/', views.change_user_password_view, {'user_type': 'teacher'}, name='change-teacher-password'),

    # =======================================
    # 5. مدیریت آزمون و درس
    # =======================================
    path('subjects/create/', views.create_subject_view, name='create-subject'),
    path('exams/create/', views.create_exam_view, name='create-exam'),
    path('exams/<int:pk>/', views.ExamDetailView.as_view(), name='exam-detail'),
    
    # ایمپورت سوالات
    path('exams/<int:exam_id>/import-questions/', views.import_questions_view, name='import-questions'),

    # =======================================
    # 6. اسکن و تصحیح (Grading Workflow)
    # =======================================
    # صفحه اسکن (نام exam-scan باید دقیقاً همین باشد تا با قالب‌ها هماهنگ شود)
    path('exams/<int:pk>/scan/', views.ExamScanView.as_view(), name='exam-scan'),
    
    # لیست وضعیت تصحیح دانش‌آموزان
    path('exams/<int:pk>/grading/', views.ExamGradingListView.as_view(), name='exam-grading-list'),

    # صفحه تصحیح دستی (Split-Screen)
    path('exams/<int:pk>/grading/<str:student_id>/', views.ExamGradingDetailView.as_view(), name='grade-detail'),
    # مسیر جایگزین برای لینک‌های احتمالی قدیمی
    path('exams/<int:pk>/grade/<str:student_id>/', views.ExamGradingDetailView.as_view(), name='exam-grading-ui'),

    # =======================================
    # 7. API و ابزارها (API Endpoints)
    # =======================================

    # --- آپلود پاسخبرگ ---
    path('api/exams/<int:exam_id>/upload/', views.UploadAnswerSheetView.as_view(), name='upload-sheet'),
    path('api/exams/<int:exam_id>/upload/alt/', views.UploadAnswerSheetView.as_view(), name='upload-answer-sheet'),

    # --- ثبت نمره (API) ---
    path('api/exams/<int:exam_id>/students/<str:student_id>/grade/', views.GradeAnswerSheetView.as_view(), name='submit-grade'),
    path('api/exams/<int:exam_id>/students/<str:student_id>/grade/alt/', views.GradeAnswerSheetView.as_view(), name='grade-answer-sheet'),

    # --- خروجی‌ها (اکسل و PDF) ---
    path('api/exams/<int:exam_id>/export/', views.ExportGradesView.as_view(), name='export-grades'),
    path('api/exams/<int:exam_id>/pdf/', views.GenerateExamPDFView.as_view(), name='generate-exam-pdf'),
]

# =======================================
# بخش حیاتی برای نمایش تصاویر
# =======================================
# این بخش باعث می‌شود تصاویر آپلود شده (پاسخبرگ‌ها) در محیط لوکال هاست نمایش داده شوند.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
