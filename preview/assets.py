"""Only these source files are available to visitor mode and the exporter."""

from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "studio/static"
FONTS = tuple(
    f"fonts/{family}-{alphabet}-{weight}-normal.woff2"
    for family in ("ibm-plex-sans", "source-serif-4")
    for alphabet in ("latin", "cyrillic")
    for weight in (400, 600)
)
STELA = "collection/544320.webp"
KMNIST = "evidence/plate.png"
DESIGN = (
    "evidence/site.css",
    "evidence/mark.svg",
    "evidence/site.js",
    "evidence/museum.js",
)
VISITOR = (STELA, KMNIST, *DESIGN, *FONTS)
