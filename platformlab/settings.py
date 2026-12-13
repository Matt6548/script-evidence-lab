"""Single-host preview. Local defaults are restricted to loopback hosts."""

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = False
MODE = os.getenv("LAB_MODE", "local")
PREVIEW = MODE == "preview"
if PREVIEW:
    SECRET_KEY = os.environ["LAB_SECRET"]
    ALLOWED_HOSTS = [os.environ["LAB_HOST"]]
    if len(SECRET_KEY) < 50 or "*" in ALLOWED_HOSTS[0]:
        raise RuntimeError("Use a random secret and a specific preview host")
elif MODE == "visitor":
    SECRET_KEY = secrets.token_urlsafe(64)
    ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
else:
    key = BASE_DIR / ".local-key"
    if not key.exists():
        with os.fdopen(
            os.open(key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
        ) as out:
            out.write(secrets.token_urlsafe(64))
    SECRET_KEY = key.read_text()
    ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]

INSTALLED_APPS = [
    "django.contrib." + x
    for x in ("auth", "contenttypes", "sessions", "messages", "staticfiles")
] + ["studio"]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "studio.middleware.Guard",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "platformlab.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "studio.language.copy",
            ]
        },
    }
]
WSGI_APPLICATION = "platformlab.wsgi.application"
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.getenv("LAB_DB", BASE_DIR / "lab.sqlite3"),
        "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 15},
    }
}
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation." + validator}
    for validator in (
        "UserAttributeSimilarityValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    )
]
AUTH_PASSWORD_VALIDATORS.append(
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    }
)
LANGUAGE_CODE = "en"
LANGUAGES = [("en", "English"), ("ru", "Русский"), ("uz", "O‘zbekcha")]
TIME_ZONE = "UTC"
USE_TZ = True
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "static-root" if PREVIEW else None
WHITENOISE_USE_FINDERS = not PREVIEW
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "/login/"
SESSION_COOKIE_AGE = 8 * 3600
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = SECURE_SSL_REDIRECT = PREVIEW
SECURE_HSTS_SECONDS = 3600 if PREVIEW else 0
SECURE_REFERRER_POLICY = "same-origin"
CSRF_COOKIE_HTTPONLY = True
DATA_UPLOAD_MAX_NUMBER_FILES = 1
DATA_UPLOAD_MAX_MEMORY_SIZE = 256 * 1024
MAX_ASSET = 5 * 1024 * 1024
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"audit": {"class": "logging.StreamHandler"}},
    "loggers": {
        "studio.audit": {"handlers": ["audit"], "level": "INFO", "propagate": False}
    },
}

if MODE not in ("local", "visitor", "preview"):
    raise RuntimeError("Unknown LAB_MODE")
GUEST_MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
if MODE == "visitor":
    ROOT_URLCONF = "preview.guest"
    DATABASES = {"default": {"ENGINE": "django.db.backends.dummy"}}
    MIDDLEWARE = GUEST_MIDDLEWARE
    TEMPLATES[0]["OPTIONS"]["context_processors"] = []
