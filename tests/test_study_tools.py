from modules.study_tools import (
    generate_summary,
    generate_notes,
    generate_flashcards,
    generate_quiz,
)


SAMPLE_TEXT = """
Python is a programming language.
Functions allow code to be reused.
Variables store values.
"""


def test_generate_summary():
    result = generate_summary(SAMPLE_TEXT)
    assert result is not None


def test_generate_notes():
    result = generate_notes(SAMPLE_TEXT)
    assert result is not None


def test_generate_flashcards():
    result = generate_flashcards(SAMPLE_TEXT)
    assert result is not None


def test_generate_quiz():
    result = generate_quiz(SAMPLE_TEXT)
    assert result is not None
    assert len(result) >= 1


def test_generate_quiz_mcq_structure_and_determinism():
    rich_text = (
        "Attention deficit hyperactivity disorder affects focus and impulsivity. "
        "Genetic influences interact strongly with environmental conditions. "
        "Neuroscience research studies brain networks involved in cognition. "
        "The default mode network activates during introspection and mind wandering. "
        "Executive control networks increase activity during goal directed tasks. "
        "Dopamine pathways support motivation and reward estimation. "
        "Short term rewards can sometimes outweigh long term planning. "
        "Behavioral therapy helps students organize study routines effectively. "
        "Consistent sleep improves working memory and classroom attention. "
        "Structured breaks reduce cognitive fatigue across longer lectures. "
        "Active recall strengthens retention better than passive rereading."
    )
    quiz1 = generate_quiz(rich_text)
    quiz2 = generate_quiz(rich_text)
    assert 1 <= len(quiz1) <= 10
    assert quiz1 == quiz2

    for q in quiz1:
        assert set(q["options"].keys()) == {"A", "B", "C", "D"}
        values = [v.casefold() for v in q["options"].values()]
        assert len(set(values)) == 4
        assert q["options"][q["correct"]] == q["answer"]
        assert q["explanation"]
        assert "________" in q["question"]


def test_generate_quiz_short_transcript_returns_empty():
    assert generate_quiz("Hello world.") == []
    assert generate_quiz("Short note here.") == []


def test_generate_quiz_indic_script_same_script_options():
    kannada_text = (
        "ಒಂದಾನೊಂದು ಕಾಲದಲ್ಲಿ ಒಂದು ಪುಟಾಣಿ ಕುರಿ ಹಳ್ಳಿಯಲ್ಲಿ ವಾಸವಾಗಿತ್ತು. "
        "ಒಂದು ದಿನ ಆ ಕುರಿ ಬಾವಿಯ ಹತ್ತಿರ ನಡೆದುಕೊಂಡು ಹೋಯಿತು. "
        "ಕುತೂಹಲದಿಂದ ಬಾವಿಯನ್ನು ನೋಡಿದಾಗ ಕಾಲು ಜಾರಿ ಒಳಗೆ ಬಿತ್ತು. "
        "ನಂತರ ಒಂದು ಕತ್ತೆ ಬಂದು ಸಹಾಯ ಮಾಡುವ ಪ್ರಯತ್ನ ಮಾಡಿತು. "
        "ಕೆಲವು ಸಮಯದ ನಂತರ ಒಂದು ಬೆಕ್ಕು ಉಪಾಯವನ್ನು ಹೇಳಿತು. "
        "ಕೊನೆಗೆ ನಾಯಿ ಬಂದು ಬಕೆಟ್ ಬಳಸಿ ಕುರಿಯನ್ನು ಕಾಪಾಡಿತು."
    )
    quiz = generate_quiz(kannada_text)
    assert len(quiz) >= 1
    for q in quiz:
        assert set(q["options"].keys()) == {"A", "B", "C", "D"}
        assert len({v.casefold() for v in q["options"].values()}) == 4
        assert q["options"][q["correct"]] == q["answer"]
        for opt in q["options"].values():
            assert any("\u0c80" <= c <= "\u0cff" for c in opt)
