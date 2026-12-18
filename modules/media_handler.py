from pathlib import Path
from urllib.parse import urlparse
import uuid

PROJECT_ROOT = Path(__file__).resolve().parent.parent
UPLOAD_FOLDER = PROJECT_ROOT / "data" / "uploads"

ALLOWED_EXTENSIONS = {
    ".mp4", ".mov", ".mkv", ".webm", ".m4v",
    ".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".mpeg"
}

MAX_UPLOAD_SIZE_MB = 500


def save_uploaded_file(uploaded_file):
    """Validate and save an uploaded video or audio file."""
    if uploaded_file is None:
        raise ValueError("Please choose a video or audio file.")

    original_name = getattr(uploaded_file, "name", "")
    extension = Path(original_name).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported video or audio format.")

    max_size = MAX_UPLOAD_SIZE_MB * 1024 * 1024
    file_size = getattr(uploaded_file, "size", None)

    if file_size is not None and file_size > max_size:
        raise ValueError(
            f"File is too large. Maximum size is {MAX_UPLOAD_SIZE_MB} MB."
        )

    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    destination = UPLOAD_FOLDER / f"{uuid.uuid4().hex}{extension}"

    try:
        with destination.open("wb") as output_file:
            while True:
                chunk = uploaded_file.read(1024 * 1024)
                if not chunk:
                    break
                output_file.write(chunk)

        if destination.stat().st_size == 0:
            raise ValueError("The selected file is empty.")

        if destination.stat().st_size > max_size:
            raise ValueError(
                f"File is too large. Maximum size is {MAX_UPLOAD_SIZE_MB} MB."
            )

        return destination

    except Exception:
        destination.unlink(missing_ok=True)
        raise


def validate_media_url(url):
    """Check basic URL structure."""
    if not isinstance(url, str):
        return False

    url = url.strip()

    if not url:
        return False

    try:
        parsed = urlparse(url)
        return (
            parsed.scheme in {"http", "https"}
            and bool(parsed.netloc)
            and not any(character.isspace() for character in url)
        )
    except ValueError:
        return False


def download_media_from_url(url):
    """Download a supported public media URL using yt-dlp."""
    if not validate_media_url(url):
        raise ValueError("Enter a valid HTTP or HTTPS media URL.")

    try:
        import yt_dlp
    except ImportError as error:
        raise RuntimeError(
            "yt-dlp is not installed. Run: pip install yt-dlp"
        ) from error

    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

    unique_name = uuid.uuid4().hex
    output_template = str(UPLOAD_FOLDER / f"{unique_name}.%(ext)s")
    max_size = MAX_UPLOAD_SIZE_MB * 1024 * 1024

    options = {
        "format": "bestvideo*+bestaudio/best",
        "merge_output_format": "mp4",
        "outtmpl": output_template,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "restrictfilenames": True,
        "socket_timeout": 60,
        "max_filesize": max_size,
        "retries": 10,
        "fragment_retries": 10,
        "extractor_retries": 5,
        "concurrent_fragment_downloads": 1,
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "en-US,en;q=0.9",
        },
    }

    try:
        with yt_dlp.YoutubeDL(options) as downloader:
            info = downloader.extract_info(url, download=True)

            if not info:
                raise RuntimeError("Could not retrieve media information.")

            downloaded_path = Path(downloader.prepare_filename(info))

            if not downloaded_path.exists():
                requested = info.get("requested_downloads") or []
                for item in requested:
                    filepath = item.get("filepath")
                    if filepath and Path(filepath).exists():
                        downloaded_path = Path(filepath)
                        break

            if not downloaded_path.exists():
                candidates = list(UPLOAD_FOLDER.glob(f"{unique_name}.*"))
                if candidates:
                    downloaded_path = candidates[0]

        if not downloaded_path.exists():
            raise RuntimeError("The downloaded media file could not be found.")

        if downloaded_path.suffix.lower() not in ALLOWED_EXTENSIONS:
            downloaded_path.unlink(missing_ok=True)
            raise ValueError("The downloaded media format is not supported.")

        if downloaded_path.stat().st_size == 0:
            downloaded_path.unlink(missing_ok=True)
            raise ValueError("The downloaded media file is empty.")

        if downloaded_path.stat().st_size > max_size:
            downloaded_path.unlink(missing_ok=True)
            raise ValueError(
                f"Downloaded file exceeds {MAX_UPLOAD_SIZE_MB} MB."
            )

        return downloaded_path

    except Exception:
        for partial_file in UPLOAD_FOLDER.glob(f"{unique_name}.*"):
            partial_file.unlink(missing_ok=True)
        raise
