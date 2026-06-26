import os
from io import BytesIO
from django.conf import settings
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.barcode import code128
import arabic_reshaper
from bidi.algorithm import get_display

def register_persian_font():
    """
    تلاش برای رجیستر کردن فونت فارسی از پوشه static/fonts
    """
    vazir_path = os.path.join(settings.BASE_DIR, 'static', 'fonts', 'Vazir.ttf')
    nazanin_path = os.path.join(settings.BASE_DIR, 'static', 'fonts', 'BNazanin.ttf')
    
    font_name = 'Helvetica' # پیش‌فرض

    if os.path.exists(vazir_path):
        pdfmetrics.registerFont(TTFont('PersianFont', vazir_path))
        font_name = 'PersianFont'
    elif os.path.exists(nazanin_path):
        pdfmetrics.registerFont(TTFont('PersianFont', nazanin_path))
        font_name = 'PersianFont'
    
    return font_name

def reshape_text(text):
    """متن فارسی را برای نمایش صحیح در PDF آماده می‌کند"""
    if not text: return ""
    try:
        reshaped_text = arabic_reshaper.reshape(str(text))
        bidi_text = get_display(reshaped_text)
        return bidi_text
    except:
        return text

def generate_exam_pdf(exam, students, questions):
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    
    # رجیستر کردن و دریافت نام فونت فعال
    FONT_NAME = register_persian_font()

    # اگر لیست دانش‌آموزان خالی بود (یعنی آزمون به کلاسی وصل نیست یا کلاس خالی است)
    if not students:
        c.setFont(FONT_NAME, 14)
        msg = "خطا: هیچ دانش‌آموزی برای این آزمون یافت نشد. لطفاً کلاس آزمون را بررسی کنید."
        c.drawCentredString(width / 2, height / 2, reshape_text(msg))
        c.showPage()
        c.save()
        buffer.seek(0)
        return buffer

    # حلقه روی تمام دانش‌آموزان برای تولید سربرگ اختصاصی
    for student in students:
        # --- رسم کادر دور صفحه ---
        c.setLineWidth(1)
        c.rect(5*mm, 5*mm, width-10*mm, height-10*mm)

        # --- تنظیمات سربرگ ---
        c.setFont(FONT_NAME, 11)
        
        # موقعیت Y برای شروع هدر
        header_y = height - 20*mm
        
        # سمت راست (اطلاعات آزمون و درس)
        c.drawRightString(width - 15*mm, header_y, reshape_text(f"آزمون: {exam.title}"))
        if exam.subject:
            c.drawRightString(width - 15*mm, header_y - 7*mm, reshape_text(f"درس: {exam.subject.name}"))
        
        # سمت چپ (اطلاعات دانش‌آموز)
        c.drawString(15*mm, header_y, reshape_text(f"نام: {student.first_name} {student.last_name}"))
        c.drawString(15*mm, header_y - 7*mm, reshape_text(f"کلاس: {student.classroom.name if student.classroom else '-'}"))
        
        # نوشتن کد متنی دانش‌آموز
        c.drawString(15*mm, header_y - 14*mm, reshape_text(f"شماره: {student.student_id}"))

        # --- تولید بارکد (بسیار مهم) ---
        barcode_value = str(student.student_id)
        barcode = code128.Code128(barcode_value, barHeight=12*mm, barWidth=0.5*mm)
        barcode_x = (width / 2) - (barcode.width / 2)
        barcode_y = height - 30*mm
        barcode.drawOn(c, barcode_x, barcode_y)
        c.setFont("Helvetica", 9)
        c.drawCentredString(width/2, barcode_y - 4*mm, barcode_value)

        # خط جداکننده سربرگ از سوالات
        c.line(10*mm, height - 40*mm, width - 10*mm, height - 40*mm)

        # --- لیست سوالات ---
        y_position = height - 55*mm
        c.setFont(FONT_NAME, 11)
        
        for idx, q in enumerate(questions, 1):
            needed_space = (getattr(q, 'answer_lines', 3) * 8 * mm) + 15 * mm
            if y_position - needed_space < 20*mm:
                c.showPage()
                c.setLineWidth(1)
                c.rect(5*mm, 5*mm, width-10*mm, height-10*mm)
                y_position = height - 20*mm
                c.setFont(FONT_NAME, 11)

            q_text = reshape_text(f"{idx}. {q.topic} (بارم: {q.score})")
            c.drawRightString(width - 15*mm, y_position, q_text)
            
            line_count = getattr(q, 'answer_lines', 3)
            c.setDash(1, 3)
            current_line_y = y_position - 8*mm
            for l in range(line_count):
                c.line(20*mm, current_line_y, width - 20*mm, current_line_y)
                current_line_y -= 8*mm
            c.setDash([])
            y_position = current_line_y - 5*mm

        c.showPage()

    c.save()
    buffer.seek(0)
    return buffer
