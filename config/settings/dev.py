import os

from .base import *  # noqa: F403

DEBUG = True
if "10.0.2.2" not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append("10.0.2.2")

OTP_RETOURNER_CODE_TEST = (
    os.getenv("OTP_RETOURNER_CODE_TEST", "true").strip().lower()
    in {"1", "true", "yes", "oui"}
)
