"""Domain objects passed between storage, engine and UI."""
from dataclasses import dataclass, field


@dataclass
class AudioFile:
    id: int
    book_id: int
    ordinal: int
    rel_path: str
    abs_path: str
    duration_ns: int = 0
    title: str | None = None
    track: str | None = None
    disc: str | None = None
    codec: str | None = None
    format: str | None = None
    sample_rate: int | None = None
    channels: int | None = None
    bitrate: int | None = None
    probe_state: str = "pending"
    file_size: int | None = None
    mtime_ns: int | None = None
    exists: bool = True

    @property
    def display(self):
        return self.title or self.rel_path


@dataclass
class Chapter:
    id: int
    book_id: int
    ordinal: int
    source: str
    title: str | None
    start_file_id: int | None
    start_ns: int
    end_file_id: int | None
    end_ns: int | None
    book_start_ns: int
    duration_ns: int
    manual: bool = False


@dataclass
class Book:
    id: int
    uuid: str
    folder_path: str | None
    title: str
    author: str | None = None
    narrator: str | None = None
    series: str | None = None
    series_index: str | None = None
    genre: str | None = None
    year: str | None = None
    language: str | None = None
    isbn: str | None = None
    description: str | None = None
    publisher: str | None = None
    grouping_mode: str = "auto"
    created_ns: int | None = None
    first_played_ns: int | None = None
    last_played_ns: int | None = None
    finished_ns: int | None = None
    total_duration_ns: int = 0
    favorite: bool = False
    status: str = "new"
    missing: bool = False
    cover_file: str | None = None
    cover_embedded_cache: str | None = None
    cover_online_cache: str | None = None
    metadata_source: str | None = None
    settings: dict = field(default_factory=dict)
    excluded: bool = False
    display_folder: str | None = None
    # joined playback state (optional)
    position_ns: int = 0
    book_position_ns: int = 0
    percent: float = 0.0
    speed: float = 1.0
    play_finished: bool = False
    files_total: int = 0

    @property
    def display_title(self):
        return self.title or self.display_folder or "Untitled audiobook"

    @property
    def remaining_ns(self):
        return max(0, (self.total_duration_ns or 0) - (self.book_position_ns or 0))


@dataclass
class Bookmark:
    id: int
    book_id: int
    uuid: str
    label: str | None
    note: str | None
    file_index: int
    file_rel_path: str | None
    position_ns: int
    book_position_ns: int
    chapter: str | None = None
    favorite: bool = False
    kind: str = "user"
    created_ns: int | None = None
    updated_ns: int | None = None


@dataclass
class Character:
    id: int
    book_id: int
    uuid: str
    name: str
    aliases: str | None = None
    role: str | None = None
    description: str | None = None
    relationships: str | None = None
    notes: str | None = None
    first_appearance_ns: int | None = None
    spoiler: bool = False
    image_path: str | None = None
    sort_order: int = 0


@dataclass
class HistoryEntry:
    id: int
    book_id: int | None
    kind: str
    file_index: int | None
    file_rel_path: str | None
    position_ns: int | None
    book_position_ns: int | None
    detail: str | None
    created_ns: int


@dataclass
class TimelinePosition:
    """A resolved point in the whole book."""
    file_index: int
    in_file_ns: int
    book_ns: int
    chapter_ordinal: int | None = None
