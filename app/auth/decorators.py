
from functools import wraps

from flask import abort, redirect, url_for, request, current_app
from flask_login import current_user


VALID_ROLES = {'SGP', 'CAO', 'MBCM'}


def role_required(*allowed_roles):
    """
    Membatasi akses endpoint berdasarkan role:
    SGP, CAO, dan MBCM.
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if current_app.config.get('LOGIN_DISABLED'):
                return f(*args, **kwargs)

            if not current_user.is_authenticated:
                return redirect(url_for('auth.login', next=request.url))

            if not current_user.is_active:
                abort(403, description="Akun tidak aktif.")

            user_role = (current_user.role or '').upper()
            normalized_allowed = {
                role.upper() for role in allowed_roles
                if role.upper() in VALID_ROLES
            }

            if user_role not in VALID_ROLES:
                abort(403, description="Role pengguna tidak dikenal.")

            if user_role not in normalized_allowed:
                abort(
                    403,
                    description="Akses ditolak: Anda tidak memiliki izin."
                )

            return f(*args, **kwargs)

        return decorated_function

    return decorator


def sgp_unit_guard(target_unit_id: int | None) -> bool:
    """
    SGP hanya dapat mengakses unit sendiri.
    CAO dan MBCM dapat melihat seluruh unit.
    """
    if not current_user.is_authenticated:
        return False

    if not current_user.is_active:
        return False

    if current_user.role == 'SGP':
        return (
            current_user.unit_id is not None
            and target_unit_id is not None
            and current_user.unit_id == target_unit_id
        )

    return current_user.role in {'CAO', 'MBCM'}