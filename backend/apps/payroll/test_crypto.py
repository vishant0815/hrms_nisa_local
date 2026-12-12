"""Unit tests for the bank-detail encryption in apps/payroll/crypto.py."""
from cryptography.fernet import Fernet
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, override_settings

from .crypto import decrypt, encrypt

KEY = Fernet.generate_key().decode()
OTHER_KEY = Fernet.generate_key().decode()


@override_settings(PAYROLL_ENCRYPTION_KEY=KEY)
class EncryptionTests(SimpleTestCase):
    def test_round_trip(self):
        token = encrypt("12345678")
        self.assertNotEqual(token, "12345678")
        self.assertNotIn("12345678", token)
        self.assertEqual(decrypt(token), "12345678")

    def test_the_same_value_encrypts_differently_each_time(self):
        # Equal bank details must not show up as equal text in the database.
        first, second = encrypt("40-11-62"), encrypt("40-11-62")
        self.assertNotEqual(first, second)
        self.assertEqual(decrypt(first), decrypt(second))

    def test_the_configured_key_is_the_one_used(self):
        token = encrypt("GB33BUKB20201555555555")
        self.assertEqual(Fernet(KEY.encode()).decrypt(token.encode()).decode(), "GB33BUKB20201555555555")

    def test_empty_values_stay_empty(self):
        self.assertEqual(encrypt(""), "")
        self.assertEqual(decrypt(""), "")

    def test_non_ascii_text_survives(self):
        self.assertEqual(decrypt(encrypt("Zoë Ó'Brien — £")), "Zoë Ó'Brien — £")

    def test_a_key_given_as_bytes_also_works(self):
        with override_settings(PAYROLL_ENCRYPTION_KEY=KEY.encode()):
            self.assertEqual(decrypt(encrypt("87654321")), "87654321")

    def test_changing_the_key_gives_a_clear_error_instead_of_garbage(self):
        token = encrypt("12345678")
        with override_settings(PAYROLL_ENCRYPTION_KEY=OTHER_KEY):
            with self.assertRaisesMessage(ImproperlyConfigured, "the encryption key has changed"):
                decrypt(token)

    def test_text_that_was_never_encrypted_is_rejected(self):
        with self.assertRaises(ImproperlyConfigured):
            decrypt("not-a-fernet-token")


class MissingKeyTests(SimpleTestCase):
    @override_settings(PAYROLL_ENCRYPTION_KEY="", DEBUG=False)
    def test_production_refuses_to_store_bank_details_without_a_key(self):
        with self.assertRaisesMessage(ImproperlyConfigured, "PAYROLL_ENCRYPTION_KEY must be set"):
            encrypt("12345678")

    @override_settings(PAYROLL_ENCRYPTION_KEY="", DEBUG=False)
    def test_empty_values_never_need_the_key(self):
        self.assertEqual(encrypt(""), "")
        self.assertEqual(decrypt(""), "")

    @override_settings(PAYROLL_ENCRYPTION_KEY="", DEBUG=True, SECRET_KEY="dev-only-secret-key-for-tests-0123456789")
    def test_development_falls_back_to_a_stable_key_from_the_secret_key(self):
        token = encrypt("12345678")
        self.assertEqual(decrypt(token), "12345678")

    def test_the_development_key_depends_on_the_secret_key(self):
        with override_settings(PAYROLL_ENCRYPTION_KEY="", DEBUG=True, SECRET_KEY="first-dev-secret-key-0123456789abcdef"):
            token = encrypt("12345678")
        with override_settings(PAYROLL_ENCRYPTION_KEY="", DEBUG=True, SECRET_KEY="second-dev-secret-key-0123456789abcde"):
            with self.assertRaises(ImproperlyConfigured):
                decrypt(token)
