from django.conf import settings
from django.contrib.auth.views import redirect_to_login
from django.urls import resolve, reverse

PUBLIC_NAMESPACES_NAMES = {"accounts:login", "accounts:register"}


class LoginRequiredMiddleware:
    """Exige autenticação em todas as rotas, exceto login/cadastro, admin e estáticos."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.user.is_authenticated:
            path = request.path
            if not (path.startswith("/admin/") or path.startswith("/" + settings.STATIC_URL)):
                try:
                    name = resolve(path).view_name
                except Exception:
                    name = None
                if name not in PUBLIC_NAMESPACES_NAMES:
                    return redirect_to_login(request.get_full_path(), reverse(settings.LOGIN_URL))
        return self.get_response(request)
