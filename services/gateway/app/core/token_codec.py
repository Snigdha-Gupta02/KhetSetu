"""Signed access tokens (JWT, HS256) built from the standard library."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from collections.abc import Callable
from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Role
from khetsetu_shared.errors import AuthenticationError

ALGORITHM = "HS256"
TOKEN_TYPE = "JWT"  # noqa: S105
TOKEN_PARTS = 3
INVALID_TOKEN = "Invalid or expired token"  # noqa: S105


def _encode_part(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode()


def _decode_part(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


class TokenCodec:
    """Creates and checks access tokens."""

    def __init__(
        self, secret: str, ttl_seconds: int, clock: Callable[[], float] = time.time
    ) -> None:
        """Set the signing secret, token lifetime and time source."""
        self._secret = secret.encode()
        self._ttl_seconds = ttl_seconds
        self._clock = clock

    @property
    def ttl_seconds(self) -> int:
        """How long a token stays valid."""
        return self._ttl_seconds

    def issue(self, actor: Actor) -> str:
        """Create a signed token for the actor."""
        issued_at = int(self._clock())
        header = {"alg": ALGORITHM, "typ": TOKEN_TYPE}
        claims = {
            "sub": str(actor.id),
            "role": actor.role.value,
            "iat": issued_at,
            "exp": issued_at + self._ttl_seconds,
        }
        signing_input = f"{self._encode_json(header)}.{self._encode_json(claims)}"
        return f"{signing_input}.{_encode_part(self._sign(signing_input))}"

    def decode(self, token: str) -> Actor:
        """Return the actor in a valid, unexpired token.

        Raises:
            AuthenticationError: If the token is malformed, forged or expired.

        """
        parts = token.split(".")
        if len(parts) != TOKEN_PARTS:
            raise AuthenticationError(INVALID_TOKEN)
        signing_input = f"{parts[0]}.{parts[1]}"
        expected = _encode_part(self._sign(signing_input))
        if not hmac.compare_digest(expected, parts[2]):
            raise AuthenticationError(INVALID_TOKEN)
        try:
            return self._read_claims(parts[0], parts[1])
        except (ValueError, KeyError, TypeError) as error:
            raise AuthenticationError(INVALID_TOKEN) from error

    def _read_claims(self, header_part: str, claims_part: str) -> Actor:
        header = json.loads(_decode_part(header_part))
        if header.get("alg") != ALGORITHM:
            raise ValueError("unexpected algorithm")
        claims = json.loads(_decode_part(claims_part))
        if int(claims["exp"]) <= self._clock():
            raise ValueError("token expired")
        return Actor(id=UUID(claims["sub"]), role=Role(claims["role"]))

    def _sign(self, signing_input: str) -> bytes:
        return hmac.new(self._secret, signing_input.encode(), hashlib.sha256).digest()

    @staticmethod
    def _encode_json(value: dict) -> str:
        return _encode_part(json.dumps(value, separators=(",", ":")).encode())
