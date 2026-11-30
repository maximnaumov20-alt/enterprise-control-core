import pytest

from app.mfa_recovery import (
    generate_recovery_codes,
    hash_recovery_code,
    verify_recovery_code,
)


def test_generate_unique_formatted_recovery_codes():
    codes = generate_recovery_codes()
    assert len(codes) == 10
    assert len(set(codes)) == 10
    assert all(len(code) == 39 for code in codes)
    assert all(len(code.replace("-", "")) == 32 for code in codes)


@pytest.mark.parametrize("count", [0, 21, True, 1.5])
def test_generate_rejects_invalid_count(count):
    with pytest.raises(ValueError):
        generate_recovery_codes(count)


def test_hash_and_verify_recovery_code():
    code = generate_recovery_codes(1)[0]
    encoded_hash = hash_recovery_code(code)
    assert code not in encoded_hash
    assert verify_recovery_code(code, encoded_hash)
    assert verify_recovery_code(code.replace("-", "").lower(), encoded_hash)
    assert not verify_recovery_code(generate_recovery_codes(1)[0], encoded_hash)


@pytest.mark.parametrize("code", ["", "not-a-code", "A" * 31, "G" * 32, None])
def test_hash_rejects_invalid_recovery_code(code):
    with pytest.raises(ValueError):
        hash_recovery_code(code)


def test_verify_fails_closed_for_malformed_inputs():
    assert not verify_recovery_code("A" * 32, "")
    assert not verify_recovery_code("A" * 32, "not-a-valid-password-hash")
    assert not verify_recovery_code("invalid", "not-a-valid-password-hash")
