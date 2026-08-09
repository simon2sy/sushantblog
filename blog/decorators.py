from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def _is_admin_user(user):
    """Return True when the user is an authenticated admin (superuser/staff)."""
    return user.is_authenticated and (user.is_superuser or user.is_staff)


def admin_required(view_func):
    """Only allow logged-in admins (superuser/staff) to access a view."""

    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not _is_admin_user(request.user):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return _wrapped