from modules.transcription import transcribe_media
from modules.chaptering import create_chapters, format_timestamp

file_path = input("Enter the audio/video file path: ")

try:
    print("\nTranscribing video...")

    result = transcribe_media(file_path)

    print("\nTRANSCRIPTION SUCCESSFUL")
    print("Detected language:", result["language"])
    print("Total segments:", len(result["segments"]))

    print("\nGenerating chapters...")

    chapters = create_chapters(result["segments"])

    print("\nCHAPTER GENERATION SUCCESSFUL")
    print("Total chapters:", len(chapters))

    for number, chapter in enumerate(chapters[:10], start=1):
        print(f"\nChapter {number}")
        print("Title:", chapter["title"])
        print(
            "Time:",
            format_timestamp(chapter["start"]),
            "-",
            format_timestamp(chapter["end"])
        )
        print("Text:", chapter["text"][:200])

except Exception as error:
    print("ERROR:", error)