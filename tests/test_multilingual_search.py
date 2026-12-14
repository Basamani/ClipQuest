import pytest

from modules.search_engine import (
    build_search_index,
    search_segments,
)


@pytest.mark.parametrize("transcript", [
    "ನಿಯಮಿತ ವ್ಯಾಯಾಮವು ಆರೋಗ್ಯವನ್ನು ಸುಧಾರಿಸುತ್ತದೆ ಮತ್ತು ದೇಹವನ್ನು ಬಲಪಡಿಸುತ್ತದೆ।",
    "नियमित व्यायाम स्वास्थ्य में सुधार करता है और शरीर को मजबूत बनाता है।",
    "క్రమం తప్పకుండా వ్యాయామం చేయడం ఆరోగ్యాన్ని మెరుగుపరుస్తుంది మరియు శరీరాన్ని బలపరుస్తుంది।",
    "தொடர்ந்து உடற்பயிற்சி செய்வது ஆரோக்கியத்தை மேம்படுத்தி உடலை வலுப்படுத்துகிறது।",
])
def test_english_query_finds_indian_language_transcript(transcript):
    segments = [
        {
            "start": 10,
            "end": 20,
            "text": transcript,
        },
        {
            "start": 30,
            "end": 40,
            "text": "The history of computers began many years ago.",
        },
    ]

    search_index = build_search_index(segments)

    results = search_segments(
        "How does regular exercise improve health?",
        search_index,
        top_k=2,
    )

    assert len(results) == 2
    
    assert results[0]["text"] == transcript