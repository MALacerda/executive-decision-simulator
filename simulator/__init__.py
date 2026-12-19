"""Executive Decision Simulator 1.0 - core (no screens).

catalog   - business areas and their starting figures (data only)
engine    - pure deterministic calculations and the notes reader
workspace - the executive's work and every allowed change to it
storage   - automatic saving on this computer
brief     - the 3-minute brief (plain text, and typeset HTML to print or save as PDF)
"""
from .brief import brief_fits, build_brief, build_brief_html
from .workspace import Workspace

__all__ = ['Workspace', 'build_brief', 'build_brief_html', 'brief_fits']
