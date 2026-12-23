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


def _paragraph_texts(essay: str) -> list[str]:
    processed = preprocess(EssayInput(title="Task 2", essay=essay))
    for p in processed.paragraphs:      # offsets must still point into the untouched essay
        assert essay[p.char_start:p.char_end] == p.text
    return [p.text for p in processed.paragraphs]


def test_single_enter_and_blank_line_give_the_same_paragraphs():
    paragraphs = ["Cities grow fast. Some people object.", 'He said "it is fine."', "In conclusion, I agree."]
    for separator in ("\n", "\r\n", "\n\n", "\n \n"):
        assert _paragraph_texts(separator.join(paragraphs)) == paragraphs


def test_blank_lines_and_single_enters_can_be_mixed():
    assert _paragraph_texts("Intro here.\n\nBody one.\nBody two.\n\nThe end.") == [
        "Intro here.", "Body one.", "Body two.", "The end."]


def test_one_paragraph_without_a_final_full_stop_does_not_merge_the_essay():
    assert len(_paragraph_texts("Intro here.\nBody one without a stop\nBody two.\nThe end.")) == 4


def test_text_wrapped_in_the_middle_of_sentences_stays_one_paragraph():
    wrapped = "Cities grow very fast and\nmany people think that the\ngovernment should act. They\nwant new roads and\nschools."
    assert _paragraph_texts(wrapped) == [wrapped]
