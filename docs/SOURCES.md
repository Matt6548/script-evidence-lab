# Sources and third-party notices

## Museum material

All eight examples come from The Metropolitan Museum of Art, New York, [Open Access](https://www.metmuseum.org/about-the-met/policies-and-documents/open-access). On 13 December 2026 each individual [Collection API](https://metmuseum.github.io/) record returned `isPublicDomain: true` with a primary image. The public-domain images and basic catalog data are available under CC0. No partnership or endorsement is implied.

The [manifest](../studio/catalog.json) supplies each object URL, accession number, museum title, date bounds, material, credit line, metadata timestamp, retrieval date, source image URL, source hash and local WebP hash. Recheck these fields before refreshing a specimen. Each original JPEG was resized to fit within 2000 × 2000 without enlargement, stripped of metadata and encoded with ImageMagick at WebP quality 89. The UI crops thumbnails, and clips and rotates the hero image for display only. Object pages and the comparison tool use the full derivative. The local titles are editorial labels. No new translation of an ancient inscription is supplied.

| Museum object | Accession | Material group |
| --- | --- | --- |
| [544320](https://www.metmuseum.org/art/collection/search/544320) | 12.184 | stone |
| [454661](https://www.metmuseum.org/art/collection/search/454661) | 2004.87 | folio |
| [327385](https://www.metmuseum.org/art/collection/search/327385) | 1988.433.3 | clay |
| [322595](https://www.metmuseum.org/art/collection/search/322595) | 31.72.3 | stone |
| [327384](https://www.metmuseum.org/art/collection/search/327384) | 1988.433.2 | clay |
| [454034](https://www.metmuseum.org/art/collection/search/454034) | 40.164.1a | folio |
| [324407](https://www.metmuseum.org/art/collection/search/324407) | 54.136.2a–d | stone |
| [322006](https://www.metmuseum.org/art/collection/search/322006) | 86.11.388 | clay |

## Components

- Selected SVGs from [Lucide Static](https://www.npmjs.com/package/lucide-static) 1.91.0 retain the [ISC and MIT notices](licenses/lucide.txt).
- The Latin and Cyrillic WOFF2 subsets at weights 400 and 600 come from Fontsource IBM Plex Sans 5.3.1 and Source Serif 4 5.3.2. [IBM Plex Sans](licenses/ibm-plex-sans.txt) and [Source Serif 4](licenses/source-serif-4.txt) include the supplied SIL Open Font License 1.1 texts. The site uses no remote font service.
- Python dependencies are installed separately from [the pinned requirements](../requirements.txt). Package metadata and installed notices identify Django, asgiref, sqlparse and pycparser as BSD-licensed, argon2-cffi and its bindings, Gunicorn, WhiteNoise and Ruff as MIT, cffi as MIT-0 and Pillow as MIT-CMU. Preserve upstream notices when redistributing packages.
- No third-party model weights, research datasets, Mirador code, browser binaries, user submissions or credentials are bundled. Screenshots show the public UI with the same attributed museum material.
