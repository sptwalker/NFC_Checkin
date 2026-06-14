import hmac
import secrets
from hashlib import sha256
from urllib.parse import urlencode

from app.core.config import settings
from app.core.security import constant_time_equal
from app.models import NfcPoint


def generate_point_code() -> str:
    return secrets.token_urlsafe(12).replace("-", "").replace("_", "")[:16]


def generate_point_secret() -> str:
    return secrets.token_urlsafe(32)


def sign_point(point: NfcPoint) -> str:
    return hmac.new(
        point.signature_secret.encode("utf-8"),
        point.code.encode("utf-8"),
        sha256,
    ).hexdigest()


def verify_point_signature(point: NfcPoint, signature: str) -> bool:
    return constant_time_equal(sign_point(point), signature)


def build_mobile_checkin_url(point: NfcPoint) -> str:
    query = urlencode({"p": point.code, "s": sign_point(point)})
    return f"{str(settings.mobile_web_url).rstrip('/')}/checkin?{query}"

