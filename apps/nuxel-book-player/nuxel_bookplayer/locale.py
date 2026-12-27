"""gettext plumbing (i18n).  English source strings, Dutch catalog optional."""
import gettext
import os

_domain = "nuxel-bookplayer"
_translation = None


def init(localedir=None):
    global _translation
    if localedir is None:
        localedir = os.environ.get("NUXEL_BOOKPLAYER_LOCALEDIR")
    try:
        _translation = gettext.translation(_domain, localedir=localedir, fallback=True)
    except Exception:  # pragma: no cover - never fatal
        _translation = gettext.NullTranslations()
    _translation.install()
    return _translation


def _(message):
    if _translation is None:
        return gettext.gettext(message)
    return _translation.gettext(message)


def N_(message):  # noqa: N802 - gettext convention
    return message
