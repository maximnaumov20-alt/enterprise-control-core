"""Shared password hashing configuration, independent of the API application."""

from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()
