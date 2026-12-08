"""Folder-based audiobook discovery.

A *root* directory is scanned recursively.  Audio files are grouped into
audiobooks using these rules (in order):

1. Administrative directories (``!Smart AudioBook Player Statistics``, hidden
   dirs unless enabled, excluded subtrees) are pruned.
2. Numbered media folders (``CD 1``, ``Disc 2``, ``Part 3`` …) are folded into
   their parent book.
3. ``Chapter N``-style chapter folders are folded into their parent book.
4. Optional author grouping: ``Root/Author/Book/`` becomes one book per
   ``Book`` folder named from the book folder; a shallow author folder with
   loose audio files becomes a book named ``Author - <author>``.
5. Any directory containing at least one audio file is a book.
6. Files are ordered by natural sort, then disc/track tags, then user override.

The scanner never modifies, renames, moves or hashes audio files.
"""
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from .constants import (
    ADMIN_DIR_NAMES, AUDIO_EXTENSIONS, CHAPTER_DIR_RE, DISC_DIR_RE,
    SKIP_FILE_PREFIXES, SKIP_FILE_SUFFIXES,
)
from .util import natural_key

_DISC = re.compile(DISC_DIR_RE, re.I)
_CHAPTER = re.compile(CHAPTER_DIR_RE, re.I)


@dataclass
class ScanFile:
    abs_path: str
    rel_path: str
    size: int
    mtime_ns: int
    name: str


@dataclass
class ScanBook:
    folder: str
    name: str
    files: list = field(default_factory=list)
    author_hint: str | None = None
    grouping: str = "auto"


@dataclass
class ScanIssue:
    path: str
    reason: str


@dataclass
class ScanResult:
    books: list = field(default_factory=list)
    issues: list = field(default_factory=list)
    visited_dirs: int = 0
    audio_files: int = 0
    errors: list = field(default_factory=list)

    def is_empty(self):
        return not self.books


@dataclass
class ScanOptions:
    hidden: bool = False
    author_grouping: bool = False
    chapter_folders: bool = True
    disc_folders: bool = True
    merge_min_files: int = 1  # dirs with files are books; kept for grouping rules
    follow_symlinks: bool = False
    exclusions: list = field(default_factory=list)


def _is_admin(name, hidden):
    low = name.casefold()
    if low in ADMIN_DIR_NAMES:
        return True
    if not hidden and name.startswith("."):
        return True
    if name.startswith("!_") or low.startswith("!smart audiobook player"):
        return True
    return False


def _is_skip_file(name):
    if any(name.startswith(p) for p in SKIP_FILE_PREFIXES):
        return True
    low = name.casefold()
    return any(low.endswith(s) for s in SKIP_FILE_SUFFIXES)


def is_audio(name):
    return Path(name).suffix.casefold() in AUDIO_EXTENSIONS


class ExclusionMatcher:
    def __init__(self, patterns):
        self.patterns = []
        for pat in patterns or []:
            pat = str(pat).strip()
            if not pat:
                continue
            if pat.startswith("glob:"):
                import fnmatch
                self.patterns.append(("glob", fnmatch.fnmatchcase, pat[5:]))
            elif pat.startswith("re:"):
                self.patterns.append(("re", re.compile(pat[3:]), pat[3:]))
            else:
                self.patterns.append(("prefix", os.path.normpath(os.path.expanduser(pat)), pat))

    def matches(self, path):
        norm = os.path.normpath(str(path))
        for kind, fn, pat in self.patterns:
            if kind == "prefix":
                if norm == pat or norm.startswith(pat + os.sep):
                    return True
            elif kind == "glob":
                if fn(norm, pat) or fn(os.path.basename(norm), pat):
                    return True
            else:
                if fn.search(norm):
                    return True
        return False


def _walk(root: Path, options: ScanOptions, result: ScanResult,
          exclusions: ExclusionMatcher):
    """Yield (dir, files) for every visited directory, pruning admin/loops."""
    visited_inodes = set()
    stack = [root]
    while stack:
        directory = stack.pop()
        try:
            st = os.stat(directory, follow_symlinks=options.follow_symlinks)
        except OSError as exc:
            result.errors.append(f"{directory}: {exc.strerror or exc}")
            continue
        if (st.st_dev, st.st_ino) in visited_inodes:
            continue
        visited_inodes.add((st.st_dev, st.st_ino))
        result.visited_dirs += 1
        try:
            entries = list(os.scandir(directory))
        except OSError as exc:
            result.errors.append(f"{directory}: {exc.strerror or exc}")
            continue
        files = []
        subdirs = []
        for entry in entries:
            name = entry.name
            try:
                is_dir = entry.is_dir(follow_symlinks=options.follow_symlinks)
                is_file = entry.is_file(follow_symlinks=options.follow_symlinks)
                is_link = entry.is_symlink()
            except OSError as exc:
                # An entry we cannot even stat is a real accessibility problem;
                # record it instead of silently dropping a subtree.
                result.errors.append(f"{entry.path}: {exc.strerror or exc}")
                continue
            if is_dir:
                if is_link and not options.follow_symlinks:
                    continue
                if _is_admin(name, options.hidden):
                    continue
                if exclusions.matches(entry.path):
                    continue
                subdirs.append(Path(entry.path))
            elif is_file:
                if _is_skip_file(name) or not is_audio(name):
                    continue
                if exclusions.matches(entry.path):
                    continue
                try:
                    fst = entry.stat(follow_symlinks=options.follow_symlinks)
                except OSError as exc:
                    result.errors.append(f"{entry.path}: {exc.strerror or exc}")
                    continue
                files.append(ScanFile(
                    abs_path=entry.path, rel_path=name, size=fst.st_size,
                    mtime_ns=fst.st_mtime_ns, name=name))
        result.audio_files += len(files)
        yield directory, files
        # deterministic descent order
        subdirs.sort(key=lambda p: natural_key(p.name), reverse=True)
        stack.extend(subdirs)


def _fold_discs(directory: Path, root: Path):
    """Return True if directory is a numbered media folder to fold upward."""
    return bool(_DISC.match(directory.name))


def _fold_chapters(directory: Path):
    return bool(_CHAPTER.match(directory.name))


def discover(root, options: ScanOptions | None = None) -> ScanResult:
    root = Path(root)
    options = options or ScanOptions()
    result = ScanResult()
    try:
        root = root.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ValueError(f"audiobook directory is not accessible: {root} ({exc})")
    if not root.is_dir():
        raise ValueError(f"not a directory: {root}")
    if not os.access(root, os.R_OK):
        raise ValueError(f"directory is not readable: {root}")
    exclusions = ExclusionMatcher(options.exclusions)

    collected = []  # (dir, files)
    for directory, files in _walk(root, options, result, exclusions):
        if files:
            collected.append((directory, files))

    # Build ownership: each file belongs to the deepest directory that itself
    # has audio, unless that directory is a disc/chapter folder, in which case
    # walk up to the nearest non-disc, non-chapter ancestor.
    membership = {}  # dir -> list[ScanFile]
    for directory, files in collected:
        target = directory
        if options.disc_folders or options.chapter_folders:
            guard = 0
            while target != root and guard < 32:
                is_disc = options.disc_folders and _fold_discs(target, root)
                is_chap = options.chapter_folders and _fold_chapters(target)
                if not (is_disc or is_chap):
                    break
                target = target.parent
                guard += 1
        membership.setdefault(target, []).extend(files)

    # Author grouping: Root/Author/Book/... -> if the parent of a book folder is
    # a direct child of root and holds no own audio, it is treated as author.
    books = []
    own_audio_dirs = {d for d, _ in collected}
    for folder, files in membership.items():
        author_hint = None
        grouping = "auto"
        if options.author_grouping and folder != root:
            parent = folder.parent
            if parent == root and folder.name and not _DISC.match(folder.name) \
                    and not _CHAPTER.match(folder.name):
                # shallow book directly under root -> author is unknown here
                grouping = "root-child"
            elif parent.parent == root and parent not in own_audio_dirs:
                author_hint = parent.name
                grouping = "author"
        books.append(ScanBook(
            folder=str(folder),
            name=folder.name if folder != root else root.name,
            files=sorted(files, key=lambda f: natural_key(f.rel_path)),
            author_hint=author_hint,
            grouping=grouping))

    for book in books:
        base = book.folder
        for f in book.files:
            try:
                f.rel_path = os.path.relpath(f.abs_path, base)
            except ValueError:
                pass
        book.files.sort(key=lambda f: natural_key(f.rel_path))
    books.sort(key=lambda b: natural_key(b.name))
    result.books = books
    return result


def scan_paths(paths, options: ScanOptions | None = None):
    """Scan multiple roots and de-duplicate books that appear twice (nested roots)."""
    options = options or ScanOptions()
    seen = {}
    issues = []
    aggregate = ScanResult()
    for p in paths:
        try:
            res = discover(p, options)
        except ValueError as exc:
            issues.append(ScanIssue(str(p), str(exc)))
            continue
        aggregate.visited_dirs += res.visited_dirs
        aggregate.audio_files += res.audio_files
        aggregate.errors.extend(res.errors)
        for book in res.books:
            real = os.path.realpath(book.folder)
            if real in seen:
                continue
            seen[real] = book
            aggregate.books.append(book)
    aggregate.issues.extend(issues)
    return aggregate


def sort_files_with_tags(files, tag_lookup=None, override=None):
    """Order files by natural path, honouring disc/track tags when present.

    ``tag_lookup(rel_path) -> dict`` may return {'disc','track'} strings.
    ``override`` is an explicit list of rel_paths placed first in that order.
    """
    if override:
        rank = {p: i for i, p in enumerate(override)}
        def key(f):
            return (0, rank.get(f.rel_path, 10 ** 9), natural_key(f.rel_path))
    elif tag_lookup:
        def key(f):
            try:
                tags = tag_lookup(f.rel_path) or {}
            except Exception:
                tags = {}
            disc = _tag_int(tags.get("disc"))
            track = _tag_int(tags.get("track"))
            if track is not None:
                return (0, disc if disc is not None else 1, track,
                        natural_key(f.rel_path))
            return (1, 0, 0, natural_key(f.rel_path))
    else:
        def key(f):
            return (0, 0, 0, natural_key(f.rel_path))
    return sorted(files, key=key)


def _tag_int(value):
    if value is None or value == "":
        return None
    m = re.match(r"\s*(\d+)", str(value))
    return int(m.group(1)) if m else None
