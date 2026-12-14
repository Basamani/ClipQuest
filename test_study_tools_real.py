from modules.transcription import transcribe_media
from modules.study_tools import (
    generate_summary,
    generate_notes,
    generate_flashcards,
    generate_quiz
)

file_path = input("Enter the audio/video file path: ")

try:
    print("\nTranscribing video...")
    result = transcribe_media(file_path)

    transcript = result["text"]

    if not transcript.strip():
        print("No transcript available.")
    else:
        print("\n1. SUMMARY")
        print(generate_summary(transcript))

        print("\n2. NOTES")
        for note in generate_notes(transcript)[:10]:
            print(note)

        print("\n3. FLASHCARDS")
        for card in generate_flashcards(transcript)[:5]:
            print("Question:", card["question"])
            print("Answer:", card["answer"])

        print("\n4. QUIZ")
        for question in generate_quiz(transcript)[:5]:
            print("Question:", question["question"])
            print("Answer:", question["answer"])

        print("\nREAL VIDEO STUDY TOOLS TEST COMPLETED")

except Exception as error:
    print("ERROR:", error)