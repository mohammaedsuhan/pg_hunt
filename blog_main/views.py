from urllib.parse import urlencode

from django.contrib import auth, messages
from django.contrib.auth.models import User
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.text import slugify

from assignments.models import About
from blogs.models import (
    Blog,
    GENDER_CHOICES,
    SHARING_CHOICES,
    UserProfile,
    get_user_role,
)
from .forms import CustomerLoginForm, PGLoginForm, RegistrationForm
from .google_oauth import (
    build_google_auth_url,
    exchange_code_for_userinfo,
    is_google_oauth_configured,
)


def _resolve_username(identifier):
    """Allow login with either username or email address."""
    identifier = (identifier or '').strip()
    if '@' in identifier:
        matched = User.objects.filter(email__iexact=identifier).first()
        if matched:
            return matched.username
    return identifier


def _get_safe_next_url(request, candidate=None):
    raw_next = candidate if candidate is not None else (request.POST.get('next') or request.GET.get('next') or '')
    raw_next = raw_next.strip()
    if raw_next and url_has_allowed_host_and_scheme(raw_next, allowed_hosts={request.get_host()}):
        return raw_next
    return ''


def _build_unique_username(email, display_name=''):
    base = slugify((email.split('@')[0] if '@' in email else display_name) or 'user') or 'user'
    base = base[:30]
    candidate = base
    counter = 1
    while User.objects.filter(username=candidate).exists():
        suffix = f'-{counter}'
        candidate = f'{base[:30 - len(suffix)]}{suffix}'
        counter += 1
    return candidate


def home(request):
    featured_posts = Blog.objects.filter(is_featured=True, status='Published').select_related('category', 'author').order_by('-updated_at')
    posts = Blog.objects.filter(is_featured=False, status='Published').select_related('category', 'author').order_by('-updated_at')

    about = About.objects.first()
    context = {
        'featured_posts': featured_posts,
        'posts': posts,
        'about': about,
        'gender_choices': GENDER_CHOICES,
        'sharing_choices': SHARING_CHOICES,
    }
    return render(request, 'home.html', context)


def _handle_registration(request, role, default_redirect_name, title):
    next_url = _get_safe_next_url(request)
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            phone = form.cleaned_data.get('phone', '').strip()
            UserProfile.objects.update_or_create(
                user=user,
                defaults={'role': role, 'phone': phone},
            )
            auth.login(request, user)
            messages.success(request, f'Welcome to PG Hunt! Your {title} account is ready.')
            return redirect(next_url or default_redirect_name)
    else:
        form = RegistrationForm()
    return render(request, 'register.html', {
        'form': form,
        'account_type': title,
        'role': role,
        'next_url': next_url,
    })


def register(request):
    return _handle_registration(request, 'customer', 'home', 'Customer')


def pg_register(request):
    return _handle_registration(request, 'pg_owner', 'dashboard', 'PG Owner')


def customer_login(request):
    next_url = _get_safe_next_url(request)
    if request.method == 'POST':
        post_data = request.POST.copy()
        post_data['username'] = _resolve_username(post_data.get('username'))
        form = CustomerLoginForm(request, post_data)
        if form.is_valid():
            user = form.get_user()
            role = get_user_role(user)
            if role == 'pg_owner':
                messages.error(request, 'This account is registered as a PG Owner. Please use PG Owner Login.')
                return redirect('pg_login')
            auth.login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            return redirect(next_url or 'home')
    else:
        form = CustomerLoginForm()
    return render(request, 'login.html', {'form': form, 'login_type': 'customer', 'next_url': next_url})


def pg_login(request):
    next_url = _get_safe_next_url(request)
    if request.method == 'POST':
        post_data = request.POST.copy()
        post_data['username'] = _resolve_username(post_data.get('username'))
        form = PGLoginForm(request, post_data)
        if form.is_valid():
            user = form.get_user()
            role = get_user_role(user)
            if role not in ('pg_owner', 'admin'):
                messages.error(request, 'This account is a Customer account. Please use Customer Login.')
                return redirect('customer_login')
            auth.login(request, user)
            messages.success(request, f'Welcome to your PG Owner Dashboard, {user.first_name or user.username}!')
            return redirect(next_url or 'dashboard')
    else:
        form = PGLoginForm()
    return render(request, 'pg_login.html', {'form': form, 'login_type': 'pg_owner', 'next_url': next_url})


def google_oauth_start(request):
    role = request.GET.get('role', 'customer')
    if role not in ('customer', 'pg_owner'):
        role = 'customer'
    next_url = _get_safe_next_url(request)

    if not is_google_oauth_configured():
        messages.warning(
            request,
            'Google Sign-Up / Sign-In requires GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in your .env file '
            '(redirect URI: http://127.0.0.1:8000/auth/google/callback/).',
        )
        target_name = 'pg_login' if role == 'pg_owner' else 'customer_login'
        target_url = reverse(target_name)
        if next_url:
            target_url = f"{target_url}?{urlencode({'next': next_url})}"
        return redirect(target_url)

    auth_url = build_google_auth_url(request, role=role, next_url=next_url)
    return redirect(auth_url)


def google_oauth_callback(request):
    expected_state = request.session.pop('google_oauth_state', None)
    role = request.session.pop('google_oauth_role', 'customer')
    session_next = request.session.pop('google_oauth_next', '')
    next_url = _get_safe_next_url(request, session_next)
    fallback_login = 'pg_login' if role == 'pg_owner' else 'customer_login'

    if request.GET.get('error'):
        messages.error(request, 'Google sign-in was cancelled or denied.')
        return redirect(fallback_login)

    state = request.GET.get('state')
    code = request.GET.get('code')
    if not expected_state or state != expected_state or not code:
        messages.error(request, 'Invalid Google login state. Please try again.')
        return redirect(fallback_login)

    if not is_google_oauth_configured():
        messages.error(request, 'Google OAuth is not configured on this server.')
        return redirect(fallback_login)

    try:
        userinfo = exchange_code_for_userinfo(request, code)
    except ValueError:
        messages.error(request, 'Could not complete Google authentication. Please try again.')
        return redirect(fallback_login)

    email = (userinfo.get('email') or '').strip()
    if not email:
        messages.error(request, 'Google did not provide an email address.')
        return redirect(fallback_login)

    user = User.objects.filter(email__iexact=email).first()
    if user:
        existing_role = get_user_role(user)
        if existing_role == 'pg_owner' and role == 'customer':
            messages.error(request, 'This Google email is registered as a PG Owner. Please use PG Owner Login.')
            return redirect('pg_login')
        if existing_role == 'customer' and role == 'pg_owner':
            messages.error(request, 'This Google email is registered as a Customer. Please use Customer Login.')
            return redirect('customer_login')
    else:
        first_name = (userinfo.get('given_name') or userinfo.get('name') or email.split('@')[0])[:30]
        last_name = (userinfo.get('family_name') or '')[:30]
        username = _build_unique_username(email, first_name)
        user = User.objects.create_user(
            username=username,
            email=email,
            first_name=first_name,
            last_name=last_name,
        )
        user.set_unusable_password()
        user.save()
        UserProfile.objects.update_or_create(user=user, defaults={'role': role})

    auth.login(request, user)
    messages.success(request, f'Signed in with Google as {user.first_name or user.email}!')
    default_target = 'dashboard' if get_user_role(user) in ('pg_owner', 'admin') else 'home'
    return redirect(next_url or default_target)


def logout(request):
    auth.logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('home')
