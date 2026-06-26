# exams/urls.py

from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView
from . import views

app_name = 'exams'

urlpatterns = [
    # Root -> dashboard
    path('', RedirectView.as_view(url='dashboard/'), name='root'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),

    # Classrooms
    path('classrooms/', views.ClassroomListView.as_view(), name='classroom_list'),
    path('classrooms/create/', views.ClassroomCreateView.as_view(), name='classroom_create'),
    path('classrooms/<int:pk>/edit/', views.ClassroomUpdateView.as_view(), name='classroom_edit'),
    path('classrooms/<int:pk>/delete/', views.ClassroomDeleteView.as_view(), name='classroom_delete'),

    # Subjects
    path('subjects/', views.SubjectListView.as_view(), name='subject_list'),
    path('subjects/create/', views.SubjectCreateView.as_view(), name='subject_create'),
    path('subjects/<int:pk>/edit/', views.SubjectUpdateView.as_view(), name='subject_edit'),
    path('subjects/<int:pk>/delete/', views.SubjectDeleteView.as_view(), name='subject_delete'),

    # Teachers & Students
    path('teachers/', views.TeacherListView.as_view(), name='teacher_list'),
    path('students/', views.StudentListView.as_view(), name='student_list'),
    # Legacy hyphenated aliases (compat with older templates)
    path('teachers/', views.TeacherListView.as_view(), name='teacher-list'),
    path('students/', views.StudentListView.as_view(), name='student-list'),

    # Legacy classroom/subject/teacher/student action names (redirect to current pages)
    path('classrooms/<int:pk>/edit/', views.ClassroomUpdateView.as_view(), name='edit-classroom'),
    path('classrooms/<int:pk>/delete/', views.ClassroomDeleteView.as_view(), name='delete-classroom'),
    path('subjects/create/', views.SubjectCreateView.as_view(), name='create-subject'),
    path('subjects/', views.SubjectListView.as_view(), name='subject-list'),
    path('subjects/<int:pk>/edit/', views.SubjectUpdateView.as_view(), name='edit-subject'),
    path('subjects/<int:pk>/delete/', views.SubjectDeleteView.as_view(), name='delete-subject'),

    # Exams
    path('exams/', views.exam_list, name='exam_list'),
    # Legacy alias
    path('exams/', views.exam_list, name='exam-list'),
    path('exams/create/', views.exam_create_view, name='exam_create'),
    # Legacy/compat names (templates may reference hyphenated names)
    path('exams/create/', views.exam_create_view, name='create-exam'),
    path('exams/<int:exam_id>/edit/', views.exam_edit_view, name='exam_edit'),
    path('exams/<int:exam_id>/pdf/', views.generate_exam_pdf_view, name='exam_pdf'),
    path('exams/<int:exam_id>/', views.exam_detail, name='exam-detail'),
    path('exams/<int:exam_id>/', views.exam_detail, name='exam_detail'),
    # legacy pdf name
    path('exams/<int:exam_id>/pdf/', views.generate_exam_pdf_view, name='generate-exam-pdf'),
    path('exams/<int:exam_id>/pdf/', views.generate_exam_pdf_view, name='exam-generate-pdf'),

    # Grading
    path('exams/<int:exam_id>/grade/', views.grade_exam_view, name='grade_exam'),
    path('exams/<int:exam_id>/grade/', views.grade_exam_view, name='exam-grading-list'),
    path('answersheet/<int:answer_sheet_id>/grade/', views.grade_student_view, name='grade_student'),
    path('exams/<int:exam_id>/analytics/', views.exam_analytics_view, name='exam_analytics'),
    path('answersheet/<int:answer_sheet_id>/reconcile/', views.reconcile_sheet_view, name='reconcile_sheet'),
    path('reconcile/logs/', views.reconcile_logs_view, name='reconcile_logs'),

    # Imports
    path('import/teachers/', views.import_teachers_view, name='import_teachers'),
    path('import/students/', views.import_students_view, name='import_students'),
    # legacy import names
    path('import/teachers/', views.import_teachers_view, name='import-teachers'),
    path('import/students/', views.import_students_view, name='import-students'),

    # Teacher management actions (stubs)
    path('teachers/delete-all/', views.delete_all_teachers_view, name='delete-all-teachers'),
    path('teachers/<int:pk>/delete/', views.delete_teacher_view, name='delete-teacher'),
    path('teachers/<int:pk>/edit/', views.edit_teacher_view, name='edit-teacher'),
    path('teachers/<int:pk>/change-password/', views.change_teacher_password, name='change-teacher-password'),

    # Student management actions (stubs)
    path('students/delete-all/', views.delete_all_students_view, name='delete-all-students'),
    path('students/<str:student_id>/delete/', views.delete_student_view, name='delete-student'),
    path('students/<str:student_id>/edit/', views.edit_student_view, name='edit-student'),
    path('students/<str:student_id>/change-password/', views.change_student_password, name='change-student-password'),

    # Import UI alias
    path('import/students/ui/', views.import_students_ui_view, name='import-students-ui'),

    # Exam helpers
    path('exams/<int:exam_id>/import-questions/', views.import_questions_view, name='import-questions'),
    path('exams/<int:exam_id>/grade/<str:student_id>/', views.grade_detail, name='grade-detail'),
    path('exams/<int:exam_id>/export/', views.export_grades_excel, name='export-grades-excel'),

    # Scan / upload endpoints
    path('exams/<int:exam_id>/scan/', views.exam_scan_view, name='exam_scan'),
    path('exams/<int:exam_id>/scan/', views.exam_scan_view, name='exam-scan'),
    path('exams/<int:exam_id>/upload/', views.upload_answer_sheet, name='upload_answer_sheet'),
    path('exams/<int:exam_id>/upload/', views.upload_answer_sheet, name='upload-answer-sheet'),
    path('student/dashboard/', views.student_dashboard_view, name='student_dashboard'),
    path('teacher/dashboard/', views.teacher_dashboard_view, name='teacher_dashboard'),
    path('analytics/data/', views.analytics_data, name='analytics_data'),
    path('analytics/generate_report/', views.generate_report, name='generate_report'),
    path('analytics/reports/', views.reports_index, name='reports_index'),
    path('analytics/reports/<str:ts>/', views.report_detail, name='report_detail'),
    path('analytics/reports/<str:ts>/download/<path:filename>/', views.download_report, name='download_report'),
    path('student/answersheet/<int:answer_sheet_id>/', views.student_answer_sheet_view, name='student_answer_sheet'),
    path('students/<str:student_id>/progress/', views.student_topic_progress_view, name='student_topic_progress'),
    # API for AJAX grading
    path('api/exams/<int:exam_id>/grade/<str:student_id>/', views.api_grade_save, name='api_grade_save'),
    path('api/exams/<int:exam_id>/grade/<str:student_id>/', views.api_grade_save, name='api-grade-save'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
