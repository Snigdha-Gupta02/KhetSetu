import base64

import pytest
from khetsetu_shared.contracts.voice import MAX_AUDIO_CHARS, AudioClip, VoiceRequest
from pydantic import ValidationError

WAV = b"RIFF0000WAVEfmt "


def clip(mime="audio/wav", audio=WAV):
    return AudioClip.from_bytes(audio, mime)


def test_audio_survives_the_trip_through_text():
    assert clip().to_bytes() == WAV


def test_text_that_is_not_base64_is_refused():
    with pytest.raises(ValidationError):
        AudioClip(data="not base64!!", mime_type="audio/wav")


def test_a_wav_recording_is_accepted():
    assert VoiceRequest(audio=clip()).language == "EN"


@pytest.mark.parametrize("mime", ["audio/mpeg", "text/plain", "video/mp4"])
def test_only_wav_recordings_are_accepted(mime):
    with pytest.raises(ValidationError):
        VoiceRequest(audio=clip(mime))


def test_a_recording_over_the_limit_is_refused():
    too_big = AudioClip(
        data=base64.b64encode(b"a" * MAX_AUDIO_CHARS).decode(), mime_type="audio/wav"
    )
    with pytest.raises(ValidationError):
        VoiceRequest(audio=too_big)


def test_the_words_added_by_the_screen_are_kept_short():
    clip = AudioClip.from_bytes(b"RIFFwave", "audio/wav")
    assert VoiceRequest(audio=clip, context="Expense for farmer Ramesh:").context
    with pytest.raises(ValueError):
        VoiceRequest(audio=clip, context="x" * 151)
