from .base import *  # noqa: F403
import os

from django.core.exceptions import ImproperlyConfigured

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
if not SECRET_KEY or SECRET_KEY in {
	"cle-de-developpement-a-remplacer",
	"remplacer-par-une-cle-secrete",
}:
	raise ImproperlyConfigured("DJANGO_SECRET_KEY doit etre defini avec une valeur secrete en production.")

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
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
