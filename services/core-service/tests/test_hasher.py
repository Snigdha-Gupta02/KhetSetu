from app.core.hasher import PasswordHasher

hasher = PasswordHasher()


def test_hash_verifies_and_is_salted():
    first, second = hasher.hash_secret("secret-1"), hasher.hash_secret("secret-1")
    assert first != second
    assert "secret-1" not in first
    assert hasher.verify_secret("secret-1", first)


def test_wrong_secret_is_rejected():
    assert not hasher.verify_secret("other", hasher.hash_secret("secret-1"))


def test_malformed_hashes_are_rejected():
    for stored in ["", "plain", "scrypt$1$2$3$zz$zz", "md5$1$2$3$aa$bb", "scrypt$x$y$z$aa$bb"]:
        assert not hasher.verify_secret("secret-1", stored)


async def test_async_variants_match_sync():
    stored = await hasher.hash_secret_async("1234")
    assert await hasher.verify_secret_async("1234", stored)
    assert not await hasher.verify_secret_async("9999", stored)
