"""Unit tests for JwtVerifier supporting JWKS (RS256) and HS256."""

from datetime import datetime, timedelta, timezone
import unittest
from unittest.mock import MagicMock
from uuid import uuid4

from cryptography.hazmat.primitives.asymmetric import rsa
import jwt

from backend.app.core.config import Settings
from backend.app.core.exceptions import AuthenticationError
from backend.app.core.jwt_verifier import AuthenticatedUser, JwtVerifier


class TestJwtVerifier(unittest.TestCase):
    """Verify cryptographic signature, exp, aud, iss, and alg checks."""

    def setUp(self) -> None:
        """Generate ephemeral RSA keypair and HS256 test secret offline."""
        self.user_id = uuid4()
        self.hs_secret = "unit-test-super-secret-jwt-key-32chars"
        self.settings = Settings(
            supabase_url="https://hruhlfujutrzrbjenhbu.supabase.co",
            supabase_anon_key="anon-test-key",
            supabase_jwt_secret=self.hs_secret,
        )
        self.rsa_private = rsa.generate_private_key(
            public_exponent=65537, key_size=2048
        )
        self.rsa_public = self.rsa_private.public_key()
        self.mock_jwks = MagicMock()
        signing_key = MagicMock()
        signing_key.key = self.rsa_public
        self.mock_jwks.get_signing_key_from_jwt.return_value = signing_key
        self.verifier = JwtVerifier(
            settings=self.settings, jwks_client=self.mock_jwks
        )

    def _claims(self, offset_sec: int = 3600) -> dict[str, object]:
        """Build valid Supabase-compatible JWT claims."""
        exp = datetime.now(tz=timezone.utc) + timedelta(seconds=offset_sec)
        return {
            "sub": str(self.user_id),
            "email": "listener@example.com",
            "aud": "authenticated",
            "iss": "https://hruhlfujutrzrbjenhbu.supabase.co/auth/v1",
            "exp": int(exp.timestamp()),
        }

    def test_verify_valid_rs256_jwks_token(self) -> None:
        """Valid asymmetric RS256 token resolves via mocked PyJWKClient."""
        token = jwt.encode(
            self._claims(),
            self.rsa_private,
            algorithm="RS256",
            headers={"kid": "test-kid"},
        )
        user = self.verifier.verify(token)
        self.assertIsInstance(user, AuthenticatedUser)
        self.assertEqual(user.user_id, self.user_id)
        self.assertEqual(user.email, "listener@example.com")
        self.assertEqual(user.raw_jwt, token)

    def test_verify_valid_hs256_fallback_token(self) -> None:
        """Valid legacy HS256 token resolves via SUPABASE_JWT_SECRET."""
        token = jwt.encode(
            self._claims(), self.hs_secret, algorithm="HS256"
        )
        user = self.verifier.verify(token)
        self.assertEqual(user.user_id, self.user_id)
        self.assertEqual(user.raw_jwt, token)

    def test_rejects_expired_wrong_aud_wrong_iss_and_tampered_tokens(
        self,
    ) -> None:
        """Invalid signature, expired exp, bad aud/iss, and alg=none fail."""
        expired = jwt.encode(
            self._claims(offset_sec=-10), self.hs_secret, algorithm="HS256"
        )
        bad_aud_claims = self._claims()
        bad_aud_claims["aud"] = "wrong-audience"
        bad_aud = jwt.encode(
            bad_aud_claims, self.hs_secret, algorithm="HS256"
        )
        bad_iss_claims = self._claims()
        bad_iss_claims["iss"] = "https://evil.example.com/auth/v1"
        bad_iss = jwt.encode(
            bad_iss_claims, self.hs_secret, algorithm="HS256"
        )
        tampered = jwt.encode(
            self._claims(), "wrong-secret-key-32-characters!!",
            algorithm="HS256",
        )
        none_alg = jwt.encode(self._claims(), "", algorithm="none")

        for bad_tok in (
            "",
            "not.a.jwt",
            expired,
            bad_aud,
            bad_iss,
            tampered,
            none_alg,
        ):
            with self.assertRaises(AuthenticationError):
                self.verifier.verify(bad_tok)

    def test_jwks_client_is_cached_across_verifier_instances(self) -> None:
        """Per-request JwtVerifier instances share cached PyJWKClient."""
        v1 = JwtVerifier(settings=self.settings)
        v2 = JwtVerifier(settings=self.settings)
        self.assertIs(v1._get_jwks_client(), v2._get_jwks_client())


if __name__ == "__main__":
    unittest.main()
