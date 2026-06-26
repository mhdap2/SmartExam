import os
import django

# تنظیمات محیطی جنگو
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SmartExam.settings')
django.setup()

from exams.models import Exam, Student

def fix_mismatch():
    try:
        # 1. پیدا کردن آزمون شماره 1
        exam = Exam.objects.get(pk=1)
        exam_classroom = exam.classroom
        print(f"📘 Exam (ID: 1) belongs to Classroom: '{exam_classroom.name}' (ID: {exam_classroom.id})")

        # 2. پیدا کردن دانش‌آموز
        student_id = "403001"
        student = Student.objects.get(student_id=student_id)
        print(f"👤 Student ({student_id}) is currently in: '{student.classroom.name}' (ID: {student.classroom.id})")

        # 3. بررسی و رفع عدم تطابق
        if student.classroom != exam_classroom:
            print("⚠️  Mismatch detected! Moving student to the correct classroom...")
            student.classroom = exam_classroom
            student.save()
            print(f"✅ Success! Student {student_id} is now in '{exam_classroom.name}'.")
        else:
            print("✅ No changes needed. Student is already in the correct classroom.")

    except Exam.DoesNotExist:
        print("❌ Error: Exam ID 1 does not exist.")
    except Student.DoesNotExist:
        print("❌ Error: Student 403001 does not exist.")
    except Exception as e:
        print(f"❌ Unexpected Error: {e}")

if __name__ == "__main__":
    fix_mismatch()
