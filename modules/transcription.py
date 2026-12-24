import os
import re
from pathlib import Path
import time

DEFAULT_MODEL = "large-v3-turbo"
ENGLISH_MODEL = "tiny"
INDIC_NATIVE_SCRIPT_LANGUAGES = {"kn", "te", "hi", "ta"}
LOW_CONFIDENCE_THRESHOLD = 0.80
INDIC_VAD_PARAMETERS = {
    "min_silence_duration_ms": 500,
    "max_speech_duration_s": 15.0,
}

_models = {}


def sanitize_transcript_text(text):
    """Remove genuine UTF-8 replacement characters without altering valid script."""
    if not text:
        return ""
    cleaned = text.replace("\ufffd", "")
    cleaned = re.sub(r" {2,}", " ", cleaned)
    return cleaned.strip()


def select_model_name(language=None):
    """Select the Whisper model based on the spoken language code."""
    if language == "en":
        return ENGLISH_MODEL
    if language in INDIC_NATIVE_SCRIPT_LANGUAGES:
        return DEFAULT_MODEL
    return DEFAULT_MODEL


def get_model(model_name=DEFAULT_MODEL):
    """Load and cache the requested speech transcription model once per name."""
    if model_name not in _models:
        from faster_whisper import WhisperModel

        cpu_threads = min(8, os.cpu_count() or 4)
        print(
            f"Loading Faster-Whisper model ({model_name}, cpu_threads={cpu_threads})..."
        )

        # Prefer the local Hugging Face cache so cached models are never re-downloaded.
        try:
            _models[model_name] = WhisperModel(
                model_name,
                device="cpu",
                compute_type="int8",
                cpu_threads=cpu_threads,
                num_workers=1,
                local_files_only=True,
            )
        except (OSError, RuntimeError, ValueError):
            _models[model_name] = WhisperModel(
                model_name,
                device="cpu",
                compute_type="int8",
                cpu_threads=cpu_threads,
                num_workers=1,
            )

        print(f"Speech model '{model_name}' loaded successfully.")

    return _models[model_name]


def transcribe_media(file_path, language=None, progress_callback=None):
    """
    Transcribe audio/video.
    Automatically detect language when language is None.
    Report transcription progress and processing time.
    """

    total_start = time.time()
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Media file not found: {path}"
        )

    if path.stat().st_size == 0:
        raise ValueError(
            "The selected media file is empty."
        )

    if language is not None:
        language = language.strip().lower()

        if not language:
            language = None

    try:
        # Step 1: Load model for selected language
        model_name = select_model_name(language)

        if progress_callback:
            progress_callback(
                0.02,
                "Loading speech model..."
            )

        model_start = time.time()
        model = get_model(model_name)
        model_load_time = time.time() - model_start

        print(
            f"MODEL SELECTED: {model_name} | "
            f"LANGUAGE: {language or 'auto-detect'} | "
            f"TASK: transcribe"
        )
        print(
            f"MODEL LOADING TIME: {model_load_time:.2f} seconds"
        )

        # Step 2: Start transcription
        if progress_callback:
            progress_callback(
                0.05,
                "Detecting speech and language..."
            )

        transcription_start = time.time()
        is_indic_language = language in INDIC_NATIVE_SCRIPT_LANGUAGES
        transcribe_kwargs = {
            "language": language,
            "task": "transcribe",
            "beam_size": 1,
            "vad_filter": True,
        }
        if is_indic_language:
            transcribe_kwargs["condition_on_previous_text"] = False
            transcribe_kwargs["vad_parameters"] = dict(INDIC_VAD_PARAMETERS)

        segments, info = model.transcribe(
            str(path),
            **transcribe_kwargs,
        )

        results = []
        duration = getattr(info, "duration", None) or 0

        # Step 3: Process transcription segments
        for segment in segments:

            text = sanitize_transcript_text(segment.text)

            if text:
                results.append({
                    "start": round(segment.start, 2),
                    "end": round(segment.end, 2),
                    "text": text
                })

            if progress_callback and duration > 0:

                progress = min(
                    0.95,
                    0.05 + (segment.end / duration) * 0.90
                )

                progress_callback(
                    progress,
                    "Transcribing speech..."
                )

        transcription_time = (
            time.time() - transcription_start
        )

        # Step 4: Combine transcript
        transcript = sanitize_transcript_text(
            " ".join(item["text"] for item in results)
        )

        total_time = time.time() - total_start
        language_auto_detected = language is None
        low_confidence = bool(
            language_auto_detected
            and info.language_probability < LOW_CONFIDENCE_THRESHOLD
        )

        print("--------------------------------")
        print("CLIPQUEST PROCESSING REPORT")
        print("--------------------------------")
        print(
            f"Model used: {model_name}"
        )
        print(
            f"Media duration: {duration:.2f} seconds"
        )
        print(
            f"Detected language: {info.language}"
        )
        print(
            f"Language confidence: "
            f"{info.language_probability:.3f}"
        )
        if is_indic_language:
            print(
                f"Indic decoding: condition_on_previous_text=False | "
                f"vad_parameters={INDIC_VAD_PARAMETERS}"
            )
        if low_confidence:
            print(
                "WARNING: Low auto-detect confidence. "
                "Select the spoken language explicitly for accurate native-script transcription."
            )
        print(
            f"Transcript segments: {len(results)}"
        )
        print(
            f"Model loading time: {model_load_time:.2f} seconds"
        )
        print(
            f"Transcription time: {transcription_time:.2f} seconds"
        )
        print(
            f"Total processing time: {total_time:.2f} seconds"
        )
        print("--------------------------------")

        if progress_callback:
            progress_callback(
                1.0,
                "Transcription completed."
            )

        return {
            "language": info.language,
            "language_probability": round(
                info.language_probability, 3
            ),
            "language_auto_detected": language_auto_detected,
            "low_confidence": low_confidence,
            "model": model_name,
            "duration": round(duration, 2),
            "model_load_time": round(model_load_time, 2),
            "transcription_time": round(transcription_time, 2),
            "processing_time": round(total_time, 2),
            "segments": results,
            "text": transcript
        }

    except Exception as error:
        raise RuntimeError(
            f"Transcription failed: {error}"
        ) from error