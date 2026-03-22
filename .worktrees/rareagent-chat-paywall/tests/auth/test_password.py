"""Tests for password hashing and validation."""


from jiraflow.auth.password import (
    generate_api_key,
    generate_backup_codes,
    hash_password,
    validate_password_strength,
    verify_password,
)


class TestPasswordHashing:
    """Tests for password hashing functions."""

    def test_hash_password_creates_argon2_hash(self):
        """Password hash should use Argon2id algorithm."""
        password = "SecurePassword123!"
        hashed = hash_password(password)

        assert hashed.startswith("$argon2id$")
        assert password not in hashed

    def test_hash_password_different_each_time(self):
        """Same password should produce different hashes (due to salt)."""
        password = "SecurePassword123!"
        hash1 = hash_password(password)
        hash2 = hash_password(password)

        assert hash1 != hash2

    def test_verify_password_correct(self):
        """Correct password should verify successfully."""
        password = "SecurePassword123!"
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        """Incorrect password should fail verification."""
        password = "SecurePassword123!"
        wrong_password = "WrongPassword456!"
        hashed = hash_password(password)

        assert verify_password(wrong_password, hashed) is False

    def test_verify_password_empty(self):
        """Empty password should fail verification."""
        password = "SecurePassword123!"
        hashed = hash_password(password)

        assert verify_password("", hashed) is False


class TestPasswordStrengthValidation:
    """Tests for password strength validation."""

    def test_strong_password_passes(self):
        """Strong password should pass all checks."""
        is_valid, errors = validate_password_strength("SecureP@ssw0rd123!")

        assert is_valid is True
        assert len(errors) == 0

    def test_short_password_fails(self):
        """Password shorter than 12 chars should fail."""
        is_valid, errors = validate_password_strength("Short1!")

        assert is_valid is False
        assert any("12 characters" in e for e in errors)

    def test_no_uppercase_fails(self):
        """Password without uppercase should fail."""
        is_valid, errors = validate_password_strength("nouppercase123!")

        assert is_valid is False
        assert any("uppercase" in e for e in errors)

    def test_no_lowercase_fails(self):
        """Password without lowercase should fail."""
        is_valid, errors = validate_password_strength("NOLOWERCASE123!")

        assert is_valid is False
        assert any("lowercase" in e for e in errors)

    def test_no_digit_fails(self):
        """Password without digit should fail."""
        is_valid, errors = validate_password_strength("NoDigitsHere!!")

        assert is_valid is False
        assert any("digit" in e for e in errors)

    def test_no_special_char_fails(self):
        """Password without special character should fail."""
        is_valid, errors = validate_password_strength("NoSpecialChars123")

        assert is_valid is False
        assert any("special" in e for e in errors)

    def test_common_password_fails(self):
        """Common passwords should fail."""
        # Use a password from the common_passwords list (lowercase checked)
        is_valid, errors = validate_password_strength("Password123")

        assert is_valid is False
        assert any("common" in e for e in errors)

    def test_multiple_errors_reported(self):
        """All validation errors should be reported."""
        is_valid, errors = validate_password_strength("abc")

        assert is_valid is False
        assert len(errors) >= 4  # short, no upper, no digit, no special


class TestBackupCodes:
    """Tests for backup code generation."""

    def test_generate_backup_codes_count(self):
        """Should generate correct number of codes."""
        codes = generate_backup_codes(count=10)

        assert len(codes) == 10

    def test_generate_backup_codes_format(self):
        """Codes should be formatted as XXXX-XXXX-XXXX (14 chars with dashes)."""
        codes = generate_backup_codes(count=5)

        for code in codes:
            # Format: XXXX-XXXX-XXXX = 14 chars
            assert len(code) == 14
            # Check format: 4 chars, dash, 4 chars, dash, 4 chars
            parts = code.split("-")
            assert len(parts) == 3
            assert all(len(p) == 4 for p in parts)
            # All uppercase alphanumeric
            assert all(c.isalnum() and c.isupper() or c.isdigit() for c in code.replace("-", ""))

    def test_generate_backup_codes_unique(self):
        """All generated codes should be unique."""
        codes = generate_backup_codes(count=100)

        assert len(set(codes)) == 100

    def test_generate_backup_codes_default_count(self):
        """Default should generate 10 codes."""
        codes = generate_backup_codes()

        assert len(codes) == 10


class TestAPIKeyGeneration:
    """Tests for API key generation."""

    def test_generate_api_key_returns_tuple(self):
        """API key generation should return (key, hash) tuple."""
        result = generate_api_key()

        assert isinstance(result, tuple)
        assert len(result) == 2

        key, key_hash = result
        assert isinstance(key, str)
        assert isinstance(key_hash, str)

    def test_generate_api_key_format(self):
        """API key should have correct format with prefix."""
        key, key_hash = generate_api_key()

        # Starts with jf_test_ or jf_live_ depending on environment
        assert key.startswith("jf_")
        # Hash should be Argon2
        assert key_hash.startswith("$argon2")

    def test_generate_api_key_unique(self):
        """Each API key should be unique."""
        keys = [generate_api_key()[0] for _ in range(100)]

        assert len(set(keys)) == 100

    def test_generate_api_key_hash_verifies(self):
        """Key hash should verify against the key."""
        key, key_hash = generate_api_key()

        assert verify_password(key, key_hash) is True

    def test_generate_api_key_wrong_key_fails(self):
        """Wrong key should not verify."""
        key, key_hash = generate_api_key()
        wrong_key, _ = generate_api_key()

        assert verify_password(wrong_key, key_hash) is False
