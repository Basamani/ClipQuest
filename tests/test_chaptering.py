from modules.chaptering import create_chapters, format_timestamp


def test_create_chapters_from_segments():
    segments = [
        {"start": 0.0, "end": 3.0, "text": "Welcome to this lesson."},
        {"start": 4.0, "end": 7.0, "text": "Today we learn Python basics."},
        {"start": 20.0, "end": 24.0, "text": "Now let us discuss functions."},
    ]

    chapters = create_chapters(segments)

    assert len(chapters) >= 1

    for chapter in chapters:
        assert "start" in chapter
        assert "end" in chapter
        assert "title" in chapter
        assert "text" in chapter
        assert chapter["end"] >= chapter["start"]


def test_format_timestamp():
    assert format_timestamp(0) == "00:00:00"
    assert format_timestamp(65) == "00:01:05"
    assert format_timestamp(3661) == "01:01:01"


def test_indic_chapter_titles_preserve_native_scripts():
    samples = [
        (
            "ಒಂದಾನೊಂದು ಕಾಲದಲ್ಲಿ ಒಂದು ಪುಟಾಣಿ ಕುರಿ ಹಳ್ಳಿಯೊಂದರಲ್ಲಿ ವಾಸವಾಗಿತ್ತು.",
            "ಒಂದಾನೊಂದು ಕಾಲದಲ್ಲಿ ಒಂದು ಪುಟಾಣಿ ಕುರಿ ಹಳ್ಳಿಯೊಂದರಲ್ಲಿ ವಾಸವಾಗಿತ್ತು",
        ),
        (
            "ఒకప్పుడు ఒక చిన్న గొర్రెపిల్ల గ్రామంలో ఉండేది.",
            "ఒకప్పుడు ఒక చిన్న గొర్రెపిల్ల గ్రామంలో ఉండేది",
        ),
        (
            "एक समय की बात है एक गाँव में।",
            "एक समय की बात है एक गाँव...",
        ),
        (
            "ஒரு ஊரில் ஒரு குட்டி ஆடு இருந்தது.",
            "ஒரு ஊரில் ஒரு குட்டி ஆடு இருந்தது",
        ),
    ]

    for text, expected_title in samples:
        chapters = create_chapters([{"start": 0.0, "end": 5.0, "text": text}])
        assert len(chapters) == 1
        assert chapters[0]["title"] == expected_title
