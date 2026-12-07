from app.cli.bootstrap_admin import _valid_password


def test_bootstrap_password_requires_strength_and_not_username():
    assert _valid_password("Correct-Adm1n!Password", "admin")
    assert not _valid_password("shortA1!", "admin")
    assert not _valid_password("admin-Secret-Password-42!", "admin")
