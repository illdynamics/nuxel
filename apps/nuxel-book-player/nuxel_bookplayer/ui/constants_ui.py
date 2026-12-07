"""Quick-action toolbar catalogue (icon + label + default placement)."""

QUICK_TOOLBAR_ITEMS = {
    "sleep": {"label": "Sleep", "icon": "alarm-symbolic"},
    "volume": {"label": "Boost", "icon": "audio-volume-high-symbolic"},
    "eq": {"label": "EQ", "icon": "audio-equalizer-symbolic"},
    "speed": {"label": "Speed", "icon": "media-playback-speed-symbolic"},
    "characters": {"label": "People", "icon": "system-users-symbolic"},
    "bookmarks": {"label": "Marks", "icon": "bookmark-new-symbolic"},
    "lock": {"label": "Lock", "icon": "changes-prevent-symbolic"},
    "repeat": {"label": "Repeat", "icon": "media-playlist-repeat-symbolic"},
    "chapters": {"label": "Chapters", "icon": "view-list-symbolic"},
    "subtitles": {"label": "Text", "icon": "format-text-symbolic"},
    "history": {"label": "History", "icon": "document-open-recent-symbolic"},
    "notes": {"label": "Notes", "icon": "text-editor-symbolic"},
    "output": {"label": "Output", "icon": "audio-speakers-symbolic"},
    "stats": {"label": "Stats", "icon": "x-office-spreadsheet-symbolic"},
    "orientation": {"label": "Rotate", "icon": "object-rotate-right-symbolic"},
}

DEFAULT_TOOLBAR = ["sleep", "speed", "bookmarks", "chapters", "eq", "characters"]
