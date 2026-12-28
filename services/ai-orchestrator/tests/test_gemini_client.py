import pytest
from app.llm.client import InvalidOutputError
from app.llm.gemini_client import GeminiClient
from google.genai.errors import ServerError
from khetsetu_shared.errors import AssistantUnavailableError
from langchain_core.exceptions import OutputParserException
from langchain_google_genai.chat_models import ChatGoogleGenerativeAIError
from pydantic import BaseModel


class Answer(BaseModel):
    value: str


class FakeRunnable:
    def __init__(self, outcomes) -> None:
        self.outcomes = list(outcomes)
        self.calls = 0

    async def ainvoke(self, messages):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class FakeProvider:
    def __init__(self, runnable) -> None:
        self._runnable = runnable

    def with_structured_output(self, schema):
        return self._runnable


def client_with(*outcomes, retries=1):
    client = GeminiClient("key", "model", 1.0, retries)
    runnable = FakeRunnable(outcomes)
    client._model = FakeProvider(runnable)
    return client, runnable


async def test_valid_answer_is_returned():
    client, _ = client_with(Answer(value="ok"))
    assert (await client.structured(Answer, "system", "text")).value == "ok"


async def test_transient_failure_is_retried_once():
    client, runnable = client_with(ServerError(503, {}), Answer(value="ok"))
    assert (await client.structured(Answer, "s", "t")).value == "ok"
    assert runnable.calls == 2


async def test_a_provider_rejection_such_as_an_unknown_model_is_not_an_internal_error():
    client, _ = client_with(
        ChatGoogleGenerativeAIError("no model"), ChatGoogleGenerativeAIError("x")
    )
    with pytest.raises(AssistantUnavailableError, match="busy"):
        await client.structured(Answer, "s", "t")


async def test_provider_failure_after_the_retry_raises_assistant_unavailable():
    client, runnable = client_with(TimeoutError(), TimeoutError())
    with pytest.raises(AssistantUnavailableError):
        await client.structured(Answer, "s", "t")
    assert runnable.calls == 2


@pytest.mark.parametrize("bad", [OutputParserException("bad"), None, "text"])
async def test_unusable_output_is_not_retried_here(bad):
    client, runnable = client_with(bad)
    with pytest.raises(InvalidOutputError):
        await client.structured(Answer, "s", "t")
    assert runnable.calls == 1


@pytest.mark.parametrize(("key", "model"), [("", "model"), ("key", "")])
async def test_missing_configuration_fails_without_calling_the_provider(key, model):
    with pytest.raises(AssistantUnavailableError, match="not set up"):
        await GeminiClient(key, model, 1.0, 1).structured(Answer, "s", "t")
