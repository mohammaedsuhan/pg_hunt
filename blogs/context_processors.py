from django.conf import settings
from .models import Category, get_user_role
from assignments.models import SocialLink


def get_categories(request):
    categories = Category.objects.all().order_by('category_name')
    return dict(categories=categories)


def get_social_links(request):
    social_links = SocialLink.objects.all()
    return dict(social_links=social_links)


def get_user_role_context(request):
    role = get_user_role(request.user)
    return {
        'user_role': role,
        'is_pg_owner_or_admin': role in ('pg_owner', 'admin'),
        'is_customer': role == 'customer',
        'google_oauth_configured': bool(
            getattr(settings, 'GOOGLE_CLIENT_ID', '') and getattr(settings, 'GOOGLE_CLIENT_SECRET', '')
        ),
    }
