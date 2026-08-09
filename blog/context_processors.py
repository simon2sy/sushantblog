def is_admin(request):
    """Expose an `is_admin` flag to all templates.

    A user counts as an admin when they are authenticated as a superuser or
    staff member. This is what the navbar and admin-only pages check.
    """
    user = request.user
    is_admin_user = bool(
        user.is_authenticated and (user.is_superuser or user.is_staff)
    )
    return {"is_admin": is_admin_user}