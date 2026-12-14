import pytest
from typing import Type, TypeVar
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class MockLLMProvider:
    """Deterministic offline provider for unit and integration testing."""

    def __init__(self, responses: dict | None = None):
        self.responses = responses or {}
        self.calls: list[dict] = []

    async def acomplete_structured(
        self,
        model: str,
        prompt: str,
        response_model: Type[T],
        temperature: float = 0.0,
        seed: int = 42,
        **kwargs,
    ) -> tuple[T, dict]:
        model_cls_name = getattr(
            response_model, "__name__", type(response_model).__name__
        )
        self.calls.append(
            {
                "model": model,
                "prompt": prompt,
                "response_model": model_cls_name,
                "temperature": temperature,
                "seed": seed,
            }
        )
        key = f"{model}:{model_cls_name}"
        if key in self.responses:
            result = self.responses[key]
        elif model_cls_name in self.responses:
            result = self.responses[model_cls_name]
        else:
            raise KeyError(f"No mock response registered for {key}")

        meta = {
            "tokens_in": 120,
            "tokens_out": 85,
            "latency_ms": 15.0,
            "cost_usd": 0.0,
            "raw_response": result.model_dump_json(),
        }
        return result, meta


@pytest.fixture
def mock_provider() -> MockLLMProvider:
    return MockLLMProvider()
