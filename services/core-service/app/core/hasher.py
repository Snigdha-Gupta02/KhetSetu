"""Salted scrypt hashing for passwords and PINs, using only the standard library."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import secrets
from dataclasses import dataclass

SCHEME = "scrypt"
COST_FACTOR = 2**14
BLOCK_SIZE = 8
PARALLELISM = 1
KEY_LENGTH = 32
SALT_BYTES = 16
SEPARATOR = "$"
STORED_PARTS = 6


@dataclass(frozen=True)
class ScryptParams:
    """The cost settings a hash was made with."""

    cost: int
    block: int
    parallelism: int


CURRENT_PARAMS = ScryptParams(COST_FACTOR, BLOCK_SIZE, PARALLELISM)


class PasswordHasher:
    """Hashes secrets and checks them in constant time."""

    def hash_secret(self, secret: str) -> str:
        """Return a self-describing hash with a fresh random salt."""
        salt = secrets.token_bytes(SALT_BYTES)
        digest = self._derive(secret, salt, CURRENT_PARAMS)
        return SEPARATOR.join(
            [SCHEME, str(COST_FACTOR), str(BLOCK_SIZE), str(PARALLELISM), salt.hex(), digest.hex()]
        )

    def verify_secret(self, secret: str, stored_hash: str) -> bool:
        """Return True if the secret matches the stored hash."""
        parts = stored_hash.split(SEPARATOR)
        if len(parts) != STORED_PARTS or parts[0] != SCHEME:
            return False
        try:
            params = ScryptParams(*(int(value) for value in parts[1:4]))
            salt, expected = bytes.fromhex(parts[4]), bytes.fromhex(parts[5])
            actual = self._derive(secret, salt, params)
        except ValueError:
            return False
        return hmac.compare_digest(actual, expected)

    async def hash_secret_async(self, secret: str) -> str:
        """Hash without blocking the event loop."""
        return await asyncio.to_thread(self.hash_secret, secret)

    async def verify_secret_async(self, secret: str, stored_hash: str) -> bool:
        """Verify without blocking the event loop."""
        return await asyncio.to_thread(self.verify_secret, secret, stored_hash)

    @staticmethod
    def _derive(secret: str, salt: bytes, params: ScryptParams) -> bytes:
        return hashlib.scrypt(
            secret.encode(),
            salt=salt,
            n=params.cost,
            r=params.block,
            p=params.parallelism,
            dklen=KEY_LENGTH,
        )
