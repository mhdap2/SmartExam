from rest_framework import serializers
from .models import Exam, Question, Student, AnswerSheet, Score

# -------------------------
# 1. سریالایزرهای پایه (جهت رفع خطای ایمپورت)
# -------------------------

class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = '__all__'

class ExamSerializer(serializers.ModelSerializer):
    class Meta:
        model = Exam
        fields = '__all__'

class AnswerSheetSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnswerSheet
        fields = '__all__'

# -------------------------
# 2. سریالایزر مخصوص داشبورد نمره‌دهی
# -------------------------

class GradingDashboardSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    student_id = serializers.CharField(source='student.student_id', read_only=True) # اصلاح شد به student_id مدل
    questions = serializers.SerializerMethodField()
    existing_scores = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = AnswerSheet
        fields = ['id', 'student_name', 'student_id', 'image_url', 'questions', 'existing_scores']

    def get_image_url(self, obj):
        if obj.scanned_image: # نام فیلد در مدل scanned_image است
            return obj.scanned_image.url
        return None

    def get_student_name(self, obj):
        # ترکیب نام و نام خانوادگی
        return f"{obj.student.first_name} {obj.student.last_name}"

    def get_questions(self, obj):
        # لیست سوالات مربوط به آزمون این پاسخبرگ
        exam = obj.exam
        questions = exam.questions.all().order_by('id')
        data = []
        for q in questions:
            data.append({
                'id': q.id,
                'text': q.text,
                'score': q.score,
                'topic': q.topic, 
                'exam': exam.id
            })
        return data

    def get_existing_scores(self, obj):
        # اگر قبلاً نمره‌ای برای این پاسخبرگ ثبت شده باشد
        # طبق مدل Score، فیلد مقدار نمره 'value' نام دارد
        scores = obj.scores.all()
        return {s.question.id: s.value for s in scores}
