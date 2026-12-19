
from .base import *  # noqa: F403
import os
import sys

from django.core.exceptions import ImproperlyConfigured

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
if not SECRET_KEY or SECRET_KEY in {
    "cle-de-developpement-a-remplacer",
    "remplacer-par-une-cle-secrete",
}:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY doit etre defini avec une valeur secrete en production.")

# On ne bloque pas le collectstatic sur Render
if "collectstatic" not in sys.argv:
    if PASSERELLE_SMS == "apps.utilisateurs.passerelle_sms.PasserelleSmsConsole" and not OTP_MODE_DEMO:
        raise ImproperlyConfigured(
            "Une passerelle de messagerie reelle doit etre configuree en production."
        )
    if OTP_MODE_DEMO and not OTP_TELEPHONES_DEMO:
        raise ImproperlyConfigured(
            "OTP_TELEPHONES_DEMO doit contenir au moins un numero pour la demo privee."
        )

DEBUG = False
OTP_RETOURNER_CODE_TEST = False
SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# --- FIX DESIGN ADMIN - WHITENOISE ---
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
] + [m for m in MIDDLEWARE if m != 'django.middleware.security.SecurityMiddleware']

STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# --- DEMO AVEC TON CONTACT ---
OTP_MODE_DEMO = os.getenv("OTP_MODE_DEMO", "True").lower() == "true"
OTP_TELEPHONES_DEMO = os.getenv("OTP_TELEPHONES_DEMO", "+237682284695")
