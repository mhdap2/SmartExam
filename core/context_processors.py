# core/context_processors.py

def user_role(request):
    """
    Context processor to provide user role in templates.
    Possible roles: 'admin', 'teacher', 'student', or None.
    """
    user = request.user
    role = None
    if user.is_authenticated:
        if user.is_superuser or user.is_staff:
            role = 'admin'
        elif hasattr(user, 'teacher_profile') and user.teacher_profile:
            role = 'teacher'
        elif hasattr(user, 'student_profile') and user.student_profile:
            role = 'student'
    return {'user_role': role}