from django.shortcuts import redirect
from django.urls import reverse

EXEMPT_PATHS = [
    '/admin/',
    '/logout/',
    '/password/change/',
    '/password/change/done/',
]


class ForcePasswordChangeMiddleware:
    """Redirect users who must change password on first login to password change view.

    Also restrict students to their dashboard: if an authenticated user is a student,
    redirect non-dashboard requests to the student dashboard so they cannot browse staff pages.
    This is a lightweight guard; view-level permissions remain the recommended protection.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, 'user', None)
        path = request.path

        # Allow static/media and exempt paths
        if any(path.startswith(p) for p in EXEMPT_PATHS) or path.startswith('/static/') or path.startswith('/media/'):
            return self.get_response(request)

        if user and user.is_authenticated:
            # If user is teacher and must change password
            t = getattr(user, 'teacher_profile', None)
            if t and getattr(t, 'force_password_change', False):
                # redirect to password change page
                return redirect(reverse('password_change'))

            s = getattr(user, 'student_profile', None)
            if s:
                # If student must change password
                if getattr(s, 'force_password_change', False):
                    return redirect(reverse('password_change'))

                # restrict access: allow only student dashboard and logout/password change
                if not path.startswith('/student/') and not path.startswith('/logout') and not path.startswith(reverse('password_change')):
                    return redirect(reverse('exams:student_dashboard'))

        return self.get_response(request)
