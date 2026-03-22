from jiraflow.auth.mfa import hash_backup_code, normalize_backup_code


def test_normalize_backup_code_accepts_formatted_and_unformatted():
    assert normalize_backup_code("ABCD-EF12-3456") == "ABCDEF123456"
    assert normalize_backup_code("abcdef123456") == "ABCDEF123456"
    assert normalize_backup_code("  abcd-ef12-3456  ") == "ABCDEF123456"


def test_hash_backup_code_is_format_insensitive():
    # Same code, different user input styles, should hash identically
    h1 = hash_backup_code("ABCD-EF12-3456")
    h2 = hash_backup_code("abcdef123456")
    h3 = hash_backup_code("ABCD-ef12-3456")

    assert h1 == h2 == h3
