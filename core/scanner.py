from dataclasses import dataclass
from pathlib import Path
from mutagen import File as MutagenFile

SUPPORTED_EXTENSIONS = {".mp3", ".wav", ".ogg", ".flac"}

@dataclass
class Track:
    file_path: str
    title: str
    artist: str
    duration: float


def format_duration(seconds: float) -> str:
    total_seconds = max(0, int(seconds))
    minutes, secs = divmod(total_seconds, 60)
    return f"{minutes:02d}:{secs:02d}"


def scan_music_folder(folder_path: str) -> list[Track]:
    root = Path(folder_path)
    if not root.exists() or not root.is_dir():
        return []

    tracks: list[Track] = []

    # rglob("*") walks through the selected folder and any subfolders
    for file_path in sorted(root.rglob("*")):
        if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        # Fallback values in case a file has no embedded ID3 tags
        title = file_path.stem
        artist = "Unknown Artist"
        duration = 0.0

        try:
            # easy=True gives a unified dictionary interface for MP3, WAV, FLAC, etc.
            audio = MutagenFile(file_path, easy=True)
            if audio is not None:
                if audio.info:
                    duration = float(getattr(audio.info, "length", 0.0))

                if audio.tags:
                    title_values = audio.tags.get("title")
                    artist_values = audio.tags.get("artist")
                    
                    if title_values:
                        title = str(title_values[0])
                    if artist_values:
                        artist = str(artist_values[0])
        except Exception:
            # If a file's tags are corrupted, still include the track using its filename
            pass

        tracks.append(
            Track(
                file_path=str(file_path.resolve()),
                title=title,
                artist=artist,
                duration=round(duration, 2),
            )
        )

    return tracks
