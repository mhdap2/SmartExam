# exams/forms.py

from django import forms
from .models import Exam, Question, Student, Teacher, Classroom, Subject

# ==========================================
# فرم‌های آپلود و عمومی
# ==========================================

class ExcelUploadForm(forms.Form):
    """فرمی ساده برای آپلود فایل‌های اکسل (سوالات، دانش‌آموزان و...)"""
    file = forms.FileField(label='انتخاب فایل اکسل')


class SetPasswordForm(forms.Form):
    """فرم تنظیم دستی رمز عبور برای کاربران"""
    new_password = forms.CharField(widget=forms.PasswordInput, label="رمز عبور جدید")
    confirm_password = forms.CharField(widget=forms.PasswordInput, label="تکرار رمز عبور")

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super(SetPasswordForm, self).__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super(SetPasswordForm, self).clean()
        password = cleaned_data.get("new_password")
        confirm_password = cleaned_data.get("confirm_password")

        if password != confirm_password:
            raise forms.ValidationError(
                "رمز عبور و تکرار آن مطابقت ندارند."
            )
        return cleaned_data

    def save(self, commit=True):
        password = self.cleaned_data["new_password"]
        self.user.set_password(password)
        if commit:
            self.user.save()
        return self.user

# ==========================================
# فرم‌های مدل (ModelForms)
# ==========================================

class ExamForm(forms.ModelForm):
    class Meta:
        model = Exam
        fields = ['title', 'subject', 'classroom', 'date']
        widgets = {
            'date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }
        labels = {
            'title': 'عنوان آزمون',
            'subject': 'درس',
            'classroom': 'کلاس',
            'date': 'تاریخ برگزاری',
        }

class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['topic', 'text', 'score', 'answer_lines']
        labels = {
            'topic': 'مبحث',
            'text': 'متن سوال (اختیاری)',
            'score': 'نمره',
            'answer_lines': 'تعداد خطوط پاسخ',
        }

class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['first_name', 'last_name', 'student_id', 'grade_level', 'major', 'classroom']
        labels = {
            'first_name': 'نام',
            'last_name': 'نام خانوادگی',
            'student_id': 'شماره دانش‌آموزی',
            'grade_level': 'پایه',
            'major': 'رشته',
            'classroom': 'کلاس',
        }

class TeacherForm(forms.ModelForm):
    class Meta:
        model = Teacher
        fields = ['first_name', 'last_name', 'personnel_code']
        labels = {
            'first_name': 'نام',
            'last_name': 'نام خانوادگی',
            'personnel_code': 'کد پرسنلی',
        }

class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ['name', 'classroom', 'teacher']
        labels = {
            'name': 'نام درس',
            'classroom': 'کلاس مربوطه',
            'teacher': 'دبیر مربوطه',
        }
