# exams/forms.py

from django import forms
from django.forms import inlineformset_factory  # <--- این ایمپورت برای رفع خطای فعلی حیاتی است
from .models import Student, Teacher, Subject, Classroom, Exam, GradeLevel, Major, Question, Score
import jdatetime

class ExcelUploadForm(forms.Form):
    file = forms.FileField(label='انتخاب فایل اکسل (.xlsx)')
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['file'].widget.attrs.update({'class': 'form-control'})

class ClassroomForm(forms.ModelForm):
    grade = forms.ModelChoiceField(queryset=GradeLevel.objects.all(), label='پایه تحصیلی', empty_label="انتخاب کنید...", required=False)
    major = forms.ModelChoiceField(queryset=Major.objects.all(), label='رشته تحصیلی', empty_label="انتخاب کنید...", required=False)

    class Meta:
        model = Classroom
        fields = ['name', 'grade', 'major']
        labels = {'name': 'نام کلاس'}
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'grade': forms.Select(attrs={'class': 'form-select'}),
            'major': forms.Select(attrs={'class': 'form-select'}),
        }

class SubjectForm(forms.ModelForm):
    classroom = forms.ModelChoiceField(queryset=Classroom.objects.all(), label='کلاس مربوطه', empty_label="انتخاب کنید...", required=False)
    teacher = forms.ModelChoiceField(queryset=Teacher.objects.all(), label='دبیر درس (مصحح اول)', empty_label="انتخاب کنید...", required=False)
    grader_second = forms.ModelChoiceField(queryset=Teacher.objects.all(), label='مصحح دوم (اختیاری)', empty_label="انتخاب کنید...", required=False)
    grader_third = forms.ModelChoiceField(queryset=Teacher.objects.all(), label='مصحح سوم (اختیاری)', empty_label="انتخاب کنید...", required=False)

    class Meta:
        model = Subject
        fields = ['name', 'classroom', 'teacher', 'grader_second', 'grader_third']
        labels = {'name': 'نام درس'}
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'classroom': forms.Select(attrs={'class': 'form-select'}),
            'teacher': forms.Select(attrs={'class': 'form-select'}),
            'grader_second': forms.Select(attrs={'class': 'form-select'}),
            'grader_third': forms.Select(attrs={'class': 'form-select'}),
        }

class ExamForm(forms.ModelForm):
    shamsi_date = forms.CharField(label='تاریخ برگزاری (شمسی: 1403/01/01)', widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '1403/xx/xx'}), required=True)
    classrooms = forms.ModelMultipleChoiceField(queryset=Classroom.objects.all(), widget=forms.SelectMultiple(attrs={'class': 'form-control', 'size': '5'}), label='کلاس‌های شرکت کننده', required=True)
    grader1 = forms.ModelChoiceField(queryset=Teacher.objects.all(), label='مصحح اول (اصلی)', empty_label="پیش‌فرض درس", required=False)
    grader2 = forms.ModelChoiceField(queryset=Teacher.objects.all(), label='مصحح دوم', empty_label="پیش‌فرض درس", required=False)
    grader3 = forms.ModelChoiceField(queryset=Teacher.objects.all(), label='مصحح سوم', empty_label="پیش‌فرض درس", required=False)

    class Meta:
        model = Exam
        fields = ['title', 'subject', 'classrooms', 'grader1', 'grader2', 'grader3']
        labels = {'title': 'عنوان آزمون', 'subject': 'درس مربوطه'}
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'subject': forms.Select(attrs={'class': 'form-select'}),
            'grader1': forms.Select(attrs={'class': 'form-select'}),
            'grader2': forms.Select(attrs={'class': 'form-select'}),
            'grader3': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.date:
            try:
                jd = jdatetime.date.fromgregorian(date=self.instance.date)
                self.fields['shamsi_date'].initial = jd.strftime("%Y/%m/%d")
            except: pass
        # If subject has a default teacher and grader1 not set, prefill grader1 field
        try:
            subj = None
            if self.instance and hasattr(self.instance, 'subject') and self.instance.subject:
                subj = self.instance.subject
            elif 'subject' in self.initial and self.initial.get('subject'):
                subj = Subject.objects.filter(pk=self.initial.get('subject')).first()
            if subj and getattr(self.instance, 'grader1', None) is None and subj.teacher:
                self.fields['grader1'].initial = subj.teacher.pk
        except Exception:
            pass

    def clean_shamsi_date(self):
        date_str = self.cleaned_data['shamsi_date'].strip()
        try:
            date_str = date_str.replace(' ', '')
            y, m, d = map(int, date_str.split('/'))
            return jdatetime.date(y, m, d).togregorian()
        except Exception:
            raise forms.ValidationError("فرمت تاریخ نامعتبر است.")

# تعریف FormSet که فایل views.py شما دنبال آن می‌گردد
QuestionFormSet = inlineformset_factory(
    Exam, Question,
    fields=['topic', 'score', 'answer_lines'],
    extra=1,
    can_delete=True,
    widgets={
        'topic': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'مبحث سوال'}),
        'score': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.25', 'placeholder': 'بارم'}),
        'answer_lines': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'تعداد خطوط'}),
    }
)

class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['first_name', 'last_name', 'student_id', 'classroom', 'grade_level', 'major']
        labels = {'first_name': 'نام', 'last_name': 'نام خانوادگی', 'student_id': 'کد دانش‌آموزی', 'classroom': 'کلاس', 'grade_level': 'پایه', 'major': 'رشته'}
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'student_id': forms.TextInput(attrs={'class': 'form-control'}),
            'classroom': forms.Select(attrs={'class': 'form-select'}),
            'grade_level': forms.Select(attrs={'class': 'form-select'}),
            'major': forms.Select(attrs={'class': 'form-select'}),
        }

class TeacherForm(forms.ModelForm):
    class Meta:
        model = Teacher
        fields = ['first_name', 'last_name', 'personnel_code']
        labels = {'first_name': 'نام', 'last_name': 'نام خانوادگی', 'personnel_code': 'کد پرسنلی'}
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'personnel_code': forms.TextInput(attrs={'class': 'form-control'}),
        }

class ScoreForm(forms.ModelForm):
    class Meta:
        model = Score
        fields = ['value']
        widgets = {
            'value': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.25'})
        }
# ادامه فایل exams/forms.py

from django.forms import inlineformset_factory
from .models import Question, Score, AnswerSheet

# فرم ثبت نمره توسط مصحح
class ScoreForm(forms.ModelForm):
    class Meta:
        model = Score
        fields = ['value']
        labels = {'value': 'نمره'}
        widgets = {
            'value': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '0.25', 'min': '0'}),
        }

# فرم‌ست برای افزودن سوالات هنگام ساخت آزمون
QuestionFormSet = inlineformset_factory(
    Exam, Question,
    fields=['topic', 'score', 'answer_lines'],
    extra=5,  # تعداد سوالات خالی که به صورت پیش‌فرض نمایش داده می‌شود
    can_delete=True,
    widgets={
        'topic': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'عنوان سوال'}),
        'score': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'بارم', 'step': '0.25'}),
        'answer_lines': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'تعداد خط'}),
    }
)
