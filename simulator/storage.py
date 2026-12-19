"""Automatic saving on this computer, so work survives a closed tab, a flat battery or a power cut.

The file lives in the user's home folder (not in the app folder, and never online):
    Windows: C:\\Users\\<you>\\.decision_simulator\\autosave.json
    Mac:     /Users/<you>/.decision_simulator/autosave.json
Set DECISION_SIM_HOME to use another folder.
"""
import json
import os
from datetime import datetime
from pathlib import Path

from .workspace import Workspace


def folder() -> Path:
    return Path(os.environ.get('DECISION_SIM_HOME') or Path.home() / '.decision_simulator')


def autosave_path() -> Path:
    return folder() / 'autosave.json'


def _write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(text, encoding='utf-8')
    os.replace(tmp, path)  # all-or-nothing: a power cut never leaves half a file


def save(ws: Workspace):
    """Write the workspace if it changed. Returns the time of the last save, or None if saving failed."""
    text = ws.to_json()
    path = autosave_path()
    try:
        if not path.exists() or path.read_text(encoding='utf-8') != text:
            _write(path, text)
        return datetime.fromtimestamp(path.stat().st_mtime)
    except OSError:
        return None


def load():
    """(workspace or None, message or None). A damaged file is set aside, never deleted."""
    path = autosave_path()
    if not path.exists():
        return None, None
    try:
        return Workspace.from_json(path.read_text(encoding='utf-8')), None
    except (OSError, ValueError, json.JSONDecodeError):
        stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
        try:
            path.rename(path.with_name(f'autosave-damaged-{stamp}.json'))
        except OSError:
            pass
        return None, 'The last autosave could not be read, so it was set aside and a fresh workspace was started.'


def keep_copy():
    """Before a full reset, keep the previous autosave as autosave-before-reset.json."""
    path = autosave_path()
    try:
        if path.exists():
            _write(path.with_name('autosave-before-reset.json'), path.read_text(encoding='utf-8'))
    except OSError:
        pass
