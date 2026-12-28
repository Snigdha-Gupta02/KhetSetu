import pytest
from khetsetu_shared.contracts.chat import MAX_MESSAGE_LENGTH, ChatOutcome
from khetsetu_shared.contracts.voice import AudioClip, VoiceRequest
from khetsetu_shared.errors import AssistantUnavailableError, ValidationAppError

from tests.conftest import make_flow
from tests.fakes import FARMER, FakeTools, FakeVoice, ScriptedLlm

GOOD = {"on_topic": True, "answer": "Sow wheat in November.", "needs_agent_check": False}
RECORDING = VoiceRequest(audio=AudioClip.from_bytes(b"RIFFwave", "audio/wav"))


def build(voice, *answers):
    return make_flow(ScriptedLlm(FarmAnswer=list(answers)), FakeTools(), voice)


async def talk(flow, request=RECORDING):
    return await flow.container.voice.talk(FARMER, request)


async def test_a_spoken_question_is_answered_like_a_typed_one_and_the_reply_is_spoken():
    flow = build(FakeVoice(heard="When should I sow wheat?"), GOOD)
    response = await talk(flow)
    assert response.transcript == "When should I sow wheat?"
    assert (response.reply.outcome, response.reply.message) == (
        ChatOutcome.REPLY,
        "Sow wheat in November.",
    )
    assert flow.voice.spoken == ["Sow wheat in November."]
    assert response.speech.to_bytes() == b"RIFFspeech"


async def test_the_spoken_words_reach_the_model_as_the_farmers_message():
    flow = build(FakeVoice(heard="  When should I sow wheat? "), GOOD)
    await talk(flow)
    assert "New question: When should I sow wheat?" in flow.llm.calls[0][1]


async def test_the_reply_is_still_sent_as_text_when_speech_is_unavailable():
    flow = build(FakeVoice(heard="When should I sow wheat?", speaking_fails=True), GOOD)
    response = await talk(flow)
    assert response.reply.message == "Sow wheat in November."
    assert response.speech is None


@pytest.mark.parametrize("heard", ["", "   "])
async def test_a_recording_with_no_speech_is_refused_without_calling_the_chat(heard):
    flow = build(FakeVoice(heard=heard))
    with pytest.raises(ValidationAppError, match="could not hear"):
        await talk(flow)
    assert flow.llm.calls == []


async def test_a_message_longer_than_a_typed_one_may_be_is_refused():
    flow = build(FakeVoice(heard="a" * (MAX_MESSAGE_LENGTH + 1)))
    with pytest.raises(ValidationAppError, match="too long"):
        await talk(flow)
    assert flow.llm.calls == []


async def test_a_recording_that_cannot_be_read_is_reported_and_nothing_is_answered():
    class DeafVoice(FakeVoice):
        async def transcribe(self, clip):
            raise AssistantUnavailableError("The assistant is busy right now.")

    flow = build(DeafVoice())
    with pytest.raises(AssistantUnavailableError):
        await talk(flow)
    assert flow.voice.spoken == []


async def test_the_words_the_screen_adds_come_before_what_was_heard():
    flow = build(FakeVoice(heard="North Field, 1350"), GOOD)
    request = VoiceRequest(audio=RECORDING.audio, context="Expense for farmer Ramesh:")
    await talk(flow, request)
    assert "Expense for farmer Ramesh: North Field, 1350" in flow.llm.calls[0][1]
