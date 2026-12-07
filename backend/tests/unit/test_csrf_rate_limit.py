from app.core.config import settings
from app.security.csrf import create_preauth_csrf_token, verify_preauth_csrf_token
from app.security.rate_limit import LoginRateLimiter


def test_signed_pre_auth_csrf_token_and_expiry():
    token = create_preauth_csrf_token(now=1000)
    assert verify_preauth_csrf_token(token, now=1001)
    assert not verify_preauth_csrf_token(token + "x", now=1001)
    assert not verify_preauth_csrf_token(token, now=2000)


def test_login_rate_limit_combines_identity_and_ip_and_expires(monkeypatch):
    monkeypatch.setattr(settings, "login_attempts_per_identity", 2)
    monkeypatch.setattr(settings, "login_attempts_per_ip", 3)
    monkeypatch.setattr(settings, "login_rate_window_seconds", 60)
    limiter = LoginRateLimiter()
    limiter.reset()
    assert not limiter.is_limited("192.0.2.8", "user-a", now=1)
    limiter.record_failure("192.0.2.8", "user-a", now=1)
    limiter.record_failure("192.0.2.8", "user-a", now=2)
    assert limiter.is_limited("192.0.2.8", "user-a", now=3)
    # Changing only the submitted username does not evade the IP-wide bucket.
    limiter.record_failure("192.0.2.8", "user-b", now=4)
    assert limiter.is_limited("192.0.2.8", "user-c", now=5)
    assert not limiter.is_limited("192.0.2.8", "user-a", now=70)
    limiter.reset()
