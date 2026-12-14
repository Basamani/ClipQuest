import pytest

from modules.study_tools import (
    generate_summary,
    generate_notes,
    generate_flashcards,
    generate_quiz,
)


@pytest.mark.parametrize("text", [
    "ಕಂಪ್ಯೂಟರ್ ವಿಜ್ಞಾನವು ತಂತ್ರಜ್ಞಾನದ ಪ್ರಮುಖ ಕ್ಷೇತ್ರವಾಗಿದೆ। "
    "ವಿದ್ಯಾರ್ಥಿಗಳು ಹೊಸ ವಿಷಯಗಳನ್ನು ಕಲಿಯಬೇಕು।",

    "कंप्यूटर विज्ञान तकनीक का एक महत्वपूर्ण क्षेत्र है। "
    "विद्यार्थियों को नई चीजें सीखनी चाहिए।",

    "కంప్యూటర్ సైన్స్ సాంకేతికతలో ముఖ్యమైన రంగం। "
    "విద్యార్థులు కొత్త విషయాలు నేర్చుకోవాలి।",

    "கணினி அறிவியல் தொழில்நுட்பத்தின் முக்கியமான துறையாகும்। "
    "மாணவர்கள் புதிய விஷயங்களைக் கற்றுக்கொள்ள வேண்டும்।",
])
def test_multilingual_study_tools(text):
    summary = generate_summary(text)
    notes = generate_notes(text)
    flashcards = generate_flashcards(text)
    quiz = generate_quiz(text)

    assert summary != "No transcript text available."
    assert len(notes) >= 1
    assert len(flashcards) >= 1
    assert len(quiz) >= 1