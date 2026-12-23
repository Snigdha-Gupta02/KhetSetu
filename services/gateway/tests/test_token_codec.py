import base64
import json
from uuid import uuid4

import pytest
from app.core.token_codec import TokenCodec
from khetsetu_shared.contracts.common import Actor, Role
from khetsetu_shared.errors import AuthenticationError
from khetsetu_shared.testing import ManualClock

ACTOR = Actor(id=uuid4(), role=Role.AGENT)


@pytest.fixture
def clock():
    return ManualClock()


@pytest.fixture
def codec(clock):
    return TokenCodec("secret-" * 5, 60, clock)


def forge_part(value: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b"=").decode()


def test_round_trip(codec):
    assert codec.decode(codec.issue(ACTOR)) == ACTOR


def test_expired_token_is_rejected(codec, clock):
    token = codec.issue(ACTOR)
    clock.now += 61
    with pytest.raises(AuthenticationError):
        codec.decode(token)


def test_tampered_payload_is_rejected(codec):
    header, _, signature = codec.issue(ACTOR).split(".")
    forged = forge_part({"sub": str(ACTOR.id), "role": "ADMIN", "exp": 1_999_999_999})
    with pytest.raises(AuthenticationError):
        codec.decode(f"{header}.{forged}.{signature}")


def test_other_secret_is_rejected(codec, clock):
    other = TokenCodec("different-secret-value-123456789", 60, clock)
    with pytest.raises(AuthenticationError):
        codec.decode(other.issue(ACTOR))


@pytest.mark.parametrize("token", ["", "a.b", "a.b.c.d", "...", "not a token"])
def test_garbage_is_rejected(codec, token):
    with pytest.raises(AuthenticationError):
        codec.decode(token)


def test_unsigned_token_with_none_algorithm_is_rejected(codec):
    token = f"{forge_part({'alg': 'none'})}.{forge_part({'sub': str(ACTOR.id), 'role': 'ADMIN'})}."
    with pytest.raises(AuthenticationError):
        codec.decode(token)
