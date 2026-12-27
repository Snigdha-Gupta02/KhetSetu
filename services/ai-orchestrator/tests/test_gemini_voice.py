import pytest
from app.llm.voice import MAX_SPOKEN_CHARS, GeminiVoice
from khetsetu_shared.contracts.voice import AudioClip
from khetsetu_shared.errors import AssistantUnavailableError
from langchain_core.messages import AIMessage

CLIP = AudioClip.from_bytes(b"RIFFwave", "audio/wav")


class FakeModel:
    def __init__(self, outcome) -> None:
        self.outcome = outcome
        self.prompts = []

    async def ainvoke(self, prompt):
        self.prompts.append(prompt)
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


def voice_with(listen=None, speak=None) -> GeminiVoice:
    voice = GeminiVoice("key", "listen-model", "speak-model", 1.0)
    voice._models["listen-model"] = listen
    voice._models["speak-model"] = speak
    return voice


async def test_the_recording_is_sent_with_a_request_to_write_down_the_words():
    model = FakeModel(AIMessage(content=[{"type": "text", "text": " Sow wheat. "}]))
    heard = await voice_with(listen=model).transcribe(CLIP)
    assert heard == "Sow wheat."
    parts = model.prompts[0][0].content
    assert parts[1] == {"type": "media", "data": CLIP.data, "mime_type": "audio/wav"}


async def test_the_reply_is_read_aloud_as_a_wav_clip():
    model = FakeModel(AIMessage(content="", additional_kwargs={"audio": b"RIFFspeech"}))
    clip = await voice_with(speak=model).speak("Sow wheat in November.")
    assert (clip.to_bytes(), clip.mime_type) == (b"RIFFspeech", "audio/wav")
    assert model.prompts == ["Sow wheat in November."]


async def test_only_the_start_of_a_very_long_reply_is_read():
    model = FakeModel(AIMessage(content="", additional_kwargs={"audio": b"RIFFx"}))
    await voice_with(speak=model).speak("a" * (MAX_SPOKEN_CHARS + 500))
    assert len(model.prompts[0]) == MAX_SPOKEN_CHARS


@pytest.mark.parametrize("failure", [TimeoutError(), AIMessage(content="")])
async def test_a_provider_failure_or_a_reply_without_audio_is_unavailable(failure):
    with pytest.raises(AssistantUnavailableError, match="busy"):
        await voice_with(speak=FakeModel(failure)).speak("hello")


@pytest.mark.parametrize(("key", "model"), [("", "listen-model"), ("key", "")])
async def test_listening_without_a_key_or_model_says_the_assistant_is_not_set_up(key, model):
    with pytest.raises(AssistantUnavailableError, match="not set up"):
        await GeminiVoice(key, model, "speak-model", 1.0).transcribe(CLIP)


@pytest.mark.parametrize(("key", "model"), [("", "speak-model"), ("key", "")])
async def test_speaking_without_a_key_or_model_says_the_assistant_is_not_set_up(key, model):
    with pytest.raises(AssistantUnavailableError, match="not set up"):
        await GeminiVoice(key, "listen-model", model, 1.0).speak("hello")
