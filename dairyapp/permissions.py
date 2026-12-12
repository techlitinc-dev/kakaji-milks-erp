from django.contrib.auth.decorators import user_passes_test

from dairyapp.models import Profile


def has_erp_access(user):
    if not user.is_authenticated:
        return False
    if user.is_staff or user.is_superuser:
        return True
    try:
        return user.profile.user_type == 'Manager'
    except Profile.DoesNotExist:
        return False


staff_required = user_passes_test(has_erp_access, login_url='login')
