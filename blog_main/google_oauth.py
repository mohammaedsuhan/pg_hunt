import json
import secrets
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.urls import reverse

GOOGLE_AUTH_URL = 'https://accounts.google.com/o/oauth2/v2/auth'
GOOGLE_TOKEN_URL = 'https://oauth2.googleapis.com/token'
GOOGLE_USERINFO_URL = 'https://www.googleapis.com/oauth2/v3/userinfo'


def is_google_oauth_configured():
    return bool(getattr(settings, 'GOOGLE_CLIENT_ID', '') and getattr(settings, 'GOOGLE_CLIENT_SECRET', ''))


def build_google_auth_url(request, role, next_url=''):
    state = secrets.token_urlsafe(24)
    request.session['google_oauth_state'] = state
    request.session['google_oauth_role'] = role
    request.session['google_oauth_next'] = next_url

    redirect_uri = request.build_absolute_uri(reverse('google_oauth_callback'))
    params = {
        'client_id': settings.GOOGLE_CLIENT_ID,
        'redirect_uri': redirect_uri,
        'response_type': 'code',
        'scope': 'openid email profile',
        'state': state,
        'access_type': 'online',
        'prompt': 'select_account',
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def exchange_code_for_userinfo(request, code):
    redirect_uri = request.build_absolute_uri(reverse('google_oauth_callback'))
    token_payload = urlencode({
        'code': code,
        'client_id': settings.GOOGLE_CLIENT_ID,
        'client_secret': settings.GOOGLE_CLIENT_SECRET,
        'redirect_uri': redirect_uri,
        'grant_type': 'authorization_code',
    }).encode('utf-8')

    token_req = Request(
        GOOGLE_TOKEN_URL,
        data=token_payload,
        headers={'Content-Type': 'application/x-www-form-urlencoded'},
        method='POST',
    )
    try:
        with urlopen(token_req, timeout=10) as resp:
            token_data = json.loads(resp.read().decode('utf-8'))
    except (HTTPError, URLError, ValueError) as exc:
        raise ValueError(f'Failed to exchange Google authorization code: {exc}') from exc

    access_token = token_data.get('access_token')
    if not access_token:
        raise ValueError('Google did not return an access token.')

    userinfo_req = Request(
        GOOGLE_USERINFO_URL,
        headers={'Authorization': f'Bearer {access_token}'},
    )
    try:
        with urlopen(userinfo_req, timeout=10) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except (HTTPError, URLError, ValueError) as exc:
        raise ValueError(f'Failed to fetch Google user profile: {exc}') from exc
