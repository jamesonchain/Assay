import math

import pytest

from assay.verify import aggregate_scores, score_teacher_forced


class TinySyntheticReferenceModel:
    """Synthetic reference model used without a GPU or model download."""

    def __call__(self, _prompt_and_tokens: list[int]) -> list[list[float]]:
        return [
            [0.0, 0.0, 0.0],
            [4.0, 0.0, 0.0],
            [0.0, 3.0, 0.0],
            [0.0, 0.0, 2.0],
        ]


def test_teacher_forced_score_with_synthetic_logits() -> None:
    logits = [
        [0.0, 0.0, 0.0],
        [4.0, 0.0, 0.0],
        [0.0, 3.0, 0.0],
        [0.0, 0.0, 2.0],
    ]

    result = score_teacher_forced(logits, prompt_length=2, provider_token_ids=[0, 2])

    assert result["agreement"] == 0.5
    assert result["sample_size"] == 2
    expected = ((4 - math.log(math.exp(4) + 2)) + (0 - math.log(math.exp(3) + 2))) / 2
    assert result["average_logprob"] == pytest.approx(expected)


def test_aggregate_scores_is_synthetic() -> None:
    result = aggregate_scores(
        [
            {"agreement": 1.0, "average_logprob": -1.0, "sample_size": 2},
            {"agreement": 0.5, "average_logprob": -3.0, "sample_size": 2},
        ]
    )

    assert result["agreement_mean"] == 0.75
    assert result["agreement_spread"] == 0.25
    assert result["logprob_mean"] == -2.0
    assert result["sample_size"] == 2


def test_tiny_synthetic_reference_model_scores_provider_tokens() -> None:
    reference = TinySyntheticReferenceModel()

    result = score_teacher_forced(reference([5, 6, 0, 2]), 2, [0, 2])

    assert result["agreement"] == 0.5
    assert result["sample_size"] == 2
