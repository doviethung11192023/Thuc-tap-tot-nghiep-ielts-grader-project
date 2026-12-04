"""Tests for numeric token parity in preprocessor word counting (RT-UX-01)."""
from schemas.input import EssayInput
from utils.preprocessor import count_words, preprocess


def test_word_count_includes_years_decimals_percentages_and_thousands():
    essay = (
        "In 1981, butter consumption peaked at 160 grams while margarine stood at 52.8%. "
        "By 2007, output reached 10,000 units across self-study programmes."
    )
    processed = preprocess(EssayInput(title="Task 1", essay=essay))
    assert processed.word_count == len(essay.split())
    assert count_words("1981 52.8% 10,000 don't well-being") == 5
