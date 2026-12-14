from pathlib import Path
import time

_model = None


def get_model():
    """Load the speech transcription model only once."""
    global _model

    if _model is None:
        from faster_whisper import WhisperModel

        print("Loading Faster-Whisper model...")

        _model = WhisperModel(
            "tiny",
            device="cpu",
            compute_type="int8",
            cpu_threads=4,
            num_workers=1
        )

        print("Speech model loaded successfully.")

    return _model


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
        # Step 1: Load model
        if progress_callback:
            progress_callback(
                0.02,
                "Loading speech model..."
            )

        model_start = time.time()
        model = get_model()
        model_load_time = time.time() - model_start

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

        segments, info = model.transcribe(
            str(path),
            language=language,
            beam_size=1,
            vad_filter=True
        )

        results = []
        duration = getattr(info, "duration", None) or 0

        # Step 3: Process transcription segments
        for segment in segments:

            text = segment.text.strip()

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
        transcript = " ".join(
            item["text"] for item in results
        )

        total_time = time.time() - total_start

        print("--------------------------------")
        print("CLIPQUEST PROCESSING REPORT")
        print("--------------------------------")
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
            "segments": results,
            "text": transcript
        }

    except Exception as error:
        raise RuntimeError(
            f"Transcription failed: {error}"
        ) from error