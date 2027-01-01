"""Fernet adapter for the existing owner-provisioned key; never creates keys."""
import os
from cryptography.fernet import Fernet, InvalidToken


class EncryptionUnavailable(RuntimeError):
    pass


class CheckInCrypto:
    def __init__(self, key):
        try:
            if not key:
                raise ValueError
            self.fernet = Fernet(key)
        except (ValueError, TypeError):
            raise EncryptionUnavailable("Daily Check-In encryption is unavailable.") from None

    @classmethod
    def configured(cls):
        # Existing Render key name is verified; its value and Fernet compatibility
        # are deliberately not accessed until authorized runtime use.
        return cls(os.environ.get("ANEIRA_ENCRYPTION_KEY"))

    def encrypt(self, value):
        if value is None:
            return None
        return self.fernet.encrypt(value.encode("utf-8"))

    def decrypt(self, value):
        if value is None:
            return None
        try:
            return self.fernet.decrypt(bytes(value)).decode("utf-8")
        except (InvalidToken, UnicodeError, ValueError, TypeError):
            raise EncryptionUnavailable("Daily Check-In data cannot be decrypted.") from None
