from django.shortcuts import redirect

class AdminRequiredMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        admin_paths = [
            '/admin-dashboard/',
        ]

        if request.path in admin_paths:
            if not request.user.is_authenticated or not request.user.is_staff:
                return redirect('admin_login')

        return self.get_response(request)
