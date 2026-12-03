from assay.compare import aggregate, compare_pair


def test_compare_text_and_unicode() -> None:
    metric = compare_pair("héllo", "héxlo")
    assert metric.first_difference == 2
    assert not metric.exact_match


def test_tokens_lengths_and_empty() -> None:
    metric = compare_pair("", "x", [], ["x"])
    assert metric.first_difference == 0
    assert aggregate([metric]).identical_percent == 0
