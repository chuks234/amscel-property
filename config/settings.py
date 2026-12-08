from pathlib import Path
import os
import dj_database_url
from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


# ==========================================
# SECURITY
# ==========================================

DEBUG = os.getenv("DEBUG", "True").lower() == "true"
SECRET_KEY = os.getenv("SECRET_KEY", "django-insecure-amscel-development-key-change-this")

def env_list(name, default=""):
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]

ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "127.0.0.1,localhost" if DEBUG else "")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

if not DEBUG:
    if len(SECRET_KEY) < 50 or len(set(SECRET_KEY)) < 5 or SECRET_KEY.startswith("django-insecure-"):
        raise ImproperlyConfigured("Set a strong production SECRET_KEY.")
    if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
        raise ImproperlyConfigured("Set explicit production ALLOWED_HOSTS.")
    if not os.getenv("DATABASE_URL"):
        raise ImproperlyConfigured("Set production DATABASE_URL.")


# ==========================================
# APPLICATIONS
# ==========================================

INSTALLED_APPS = [
    "notifications",

    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    "properties",
    "offices",
    "enquiries",
    "inspections",
    "accounts",
    "website",
    "investments",
    "careers",
    "clients",

    # CLOUDINARY
    "cloudinary",
]


# ==========================================
# MIDDLEWARE
# ==========================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "accounts.rate_limit.SubmissionLimitMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "accounts.middleware.StaffPasswordMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# ==========================================
# URLS
# ==========================================

ROOT_URLCONF = "config.urls"


# ==========================================
# TEMPLATES
# ==========================================

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",

        "DIRS": [
            BASE_DIR / "templates"
        ],

        "APP_DIRS": True,

        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


# ==========================================
# WSGI
# ==========================================

WSGI_APPLICATION = "config.wsgi.application"


# ==========================================
# DATABASE
# ==========================================

# Uses SQLite locally.
# Hosting uses PostgreSQL through DATABASE_URL.

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}"
    )
}


if not DEBUG and DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
    raise ImproperlyConfigured("Production requires PostgreSQL.")

# ==========================================
# PASSWORD VALIDATION
# ==========================================

AUTH_PASSWORD_VALIDATORS = [{
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {
            "min_length": 12,
        },
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },]


# ==========================================
# INTERNATIONALIZATION
# ==========================================

LANGUAGE_CODE = "en-us"

TIME_ZONE = "Africa/Lagos"

USE_I18N = True

USE_TZ = True


# ==========================================
# STATIC FILES
# ==========================================

STATIC_URL = "/static/"

STATICFILES_DIRS = [
    BASE_DIR / "static",
]

STATIC_ROOT = BASE_DIR / "staticfiles"


# ==========================================
# MEDIA FILES
# ==========================================

MEDIA_URL = "/media/"

MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", str(BASE_DIR / "media")))


# ==========================================
# CLOUDINARY
# ==========================================

CLOUDINARY_STORAGE = {

    "CLOUD_NAME": os.getenv(
        "CLOUDINARY_CLOUD_NAME",
        "ba90ek5l"
    ),

    "API_KEY": os.getenv(
        "CLOUDINARY_API_KEY"
    ),

    "API_SECRET": os.getenv(
        "CLOUDINARY_API_SECRET"
    ),

}


# ==========================================
# AMSCEL EMAIL NOTIFICATION CONFIGURATION
# ==========================================

EMAIL_BACKEND = (
    "django.core.mail.backends.smtp.EmailBackend"
)

EMAIL_HOST = "smtp.gmail.com"

EMAIL_PORT = 587

EMAIL_USE_TLS = True

EMAIL_USE_SSL = False

EMAIL_HOST_USER = "amscelproperties@gmail.com"

EMAIL_HOST_PASSWORD = os.getenv(
    "AMSCEL_EMAIL_PASSWORD", ""
).replace(" ", "")

DEFAULT_FROM_EMAIL = (
    "AMSCEL PROPERTY LIMITED "
    "<amscelproperties@gmail.com>"
)

SERVER_EMAIL = DEFAULT_FROM_EMAIL

EMAIL_TIMEOUT = 10

# ==========================================
# SESSION SECURITY AND INACTIVITY TIMEOUT
# ==========================================

# Expire authenticated sessions after 10 minutes.
SESSION_COOKIE_AGE = 600

# Renew the session expiry on each request.
SESSION_SAVE_EVERY_REQUEST = True

# Expire the session when the browser closes.
SESSION_EXPIRE_AT_BROWSER_CLOSE = True

# Protect session cookies.
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
# Production-only security settings

if not DEBUG:
    # Enable only behind a trusted proxy that overwrites this header.
    if os.getenv("TRUST_PROXY_HTTPS", "false").lower() == "true":
        SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True

    SESSION_COOKIE_SECURE = True

    CSRF_COOKIE_SECURE = True

    SECURE_HSTS_SECONDS = 3600

    SECURE_HSTS_INCLUDE_SUBDOMAINS = False

    SECURE_HSTS_PRELOAD = False

    # ==========================================
# LOGIN AND LOGOUT REDIRECTION
# ==========================================

LOGIN_URL = "/account/login/"

LOGIN_REDIRECT_URL = "/account/dashboard/"

LOGOUT_REDIRECT_URL = "/"
# Phase 23: private uploads outside public media
PRIVATE_CV_ROOT = Path(os.getenv("PRIVATE_CV_ROOT", str(BASE_DIR / "private_uploads")))

# Staff password recovery
PASSWORD_RESET_TIMEOUT = 900
STAFF_RESET_DOMAIN = os.getenv("STAFF_RESET_DOMAIN", "")
