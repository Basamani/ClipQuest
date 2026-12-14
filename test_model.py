from modules.transcription import get_model

print("Loading Faster-Whisper model...")

model = get_model()

print("SUCCESS: Faster-Whisper model loaded!")
print("Model:", model)