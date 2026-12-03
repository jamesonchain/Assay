from assay.prompts import load_prompts, sample_prompts


def test_pool_has_two_hundred_synthetic_rows() -> None:
    rows = load_prompts()
    assert len(rows) >= 200
    assert all(row.source == "synthetic" for row in rows)


def test_sampling_is_reproducible() -> None:
    assert [p.id for p in sample_prompts(10, 42)] == [p.id for p in sample_prompts(10, 42)]
