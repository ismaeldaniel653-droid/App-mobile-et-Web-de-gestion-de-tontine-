import os

from .base import *  # noqa: F403

DEBUG = True
OTP_RETOURNER_CODE_TEST = (
    os.getenv("OTP_RETOURNER_CODE_TEST", "true").strip().lower()
    in {"1", "true", "yes", "oui"}
)
