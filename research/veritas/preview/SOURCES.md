# Source, rights and component register · 13 December 2026

## External Latin test

Epigraphische Datenbank Heidelberg, Heidelberg Academy of Sciences and Humanities, [data release](https://github.com/epigraphic-database-heidelberg/data/tree/45f166654ab4551a1954617a0df8e56fa7724ccb), [reuse paper](https://doi.org/10.11588/heidok.00026599), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The [adapted sample](assets/edh.jsonl) and reused EDH material in the text results retain CC BY-SA 4.0. Preserve credit, revision, changes, source links and ShareAlike for adaptations. The code checks the license declaration in each selected XML document. Each record retains its XML SHA-256, TM identifier, object identifier, ancient place identifier, country as catalogued, broad function mapping and immutable GitHub link.

Read only the committed blobs. Require one primary Latin edition block, one exact keyword (Grabinschrift or Weihinschrift), an ancient place with a numeric Trismegistos key and a non-Italian modern-country field. Vatikanstaat is distinct in this field. Accept only the element subset listed in sources.py. Exclude editorial restorations, gaps, uncertainty and competing readings. Remove expansion letters. Decompose Unicode, retain only letters, convert to uppercase and restrict to A–Z. Spaces, punctuation, accents, digit numerals and line boundaries are lost. No facsimile-based verification, full schema validation or autopsy is implied.

[Selection log](assets/selection.json) reports 39,702 available numbered files, 8,940 screened before both quotas filled and 484 eligible. Exclusions in priority order were 72 by quota, zero by repeated identifiers, 291 by ancient place and one by similarity. This is a deterministic sample, not a prevalence estimate. The identifier conflict count alone understates duplicate families because quota exclusion comes first. The retained set has no repeated HD, TM or place ID. Object identity remains a catalog proxy. Related inscriptions from different places could still share a scribe, formula or historical event.

## Museum material

The Metropolitan Museum of Art, New York, [Open Access policy](https://www.metmuseum.org/hubs/open-access), [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Public catalog records and individual public-domain flags were supplied by the pinned ASTRA [catalog](https://github.com/Matt6548/script-evidence-lab/blob/48b07dabc3784753f317d85aa958953be3beff4d/studio/catalog.json). The primary JPEG hashes are inherited metadata. The actual WebP bytes were independently checked locally against this catalog. The [derived manifest](assets/museum.json) includes museum credits, URLs, dimensions, accession numbers, source and derivative hashes and pixel coordinates. Grayscale research chips are stored losslessly as base64 in assets/grayscale.json. The private HTML export resizes the whole photograph and displays original-color PNG details alongside grayscale variants. No reconstructed or generated ancient imagery.

| Object | Use |
| --- | --- |
| [544320 · 12.184](https://www.metmuseum.org/art/collection/search/544320) | Stela of the Steward Mentuwoser. Independent public museum record for the guided example. Twelve manually selected regions, including the pre-score correction to d3 |
| [322006 · 86.11.388](https://www.metmuseum.org/art/collection/search/322006) | Tablet with seal impression |
| [322595 · 31.72.3](https://www.metmuseum.org/art/collection/search/322595) | Relief panel |
| [324407 · 54.136.2a–d](https://www.metmuseum.org/art/collection/search/324407) | Fragmentary cuneiform inscription treated as a single group |
| [327384 · 1988.433.2](https://www.metmuseum.org/art/collection/search/327384) | Administrative tablet. Related accession 1988.433.3 excluded |

The museum's [ankh explanation](https://www.metmuseum.org/art/collection/search/548476) documents usage and meaning on a different object. Its image and descriptive text are not reproduced. The EDH and museum datasets remain separate. Neither is evidence of contact between the represented cultures. No user data, religious manuscript photographs, unrelated research or third-party models were added.

## Rebuild and software

From research/veritas/preview in a full project checkout with the #7 commit fetched, use the exact EDH revision below. A shallow clone of the repository's current head suffices only if that revision is present. The EDH checkout can require about 1 GiB.

```sh
work=$(mktemp -d)
git clone --no-checkout --depth 1 https://github.com/epigraphic-database-heidelberg/data.git "$work/edh"
git -C "$work/edh" fetch --depth 1 origin 45f166654ab4551a1954617a0df8e56fa7724ccb
python -B sources.py "$work/edh"
sha256sum -c SHA256SUMS
```

The prior [I.Sicily and KMNIST licenses](../SOURCES.md) and [international methods review](../RESEARCH.md) remain in force for their respective materials. [EpiDoc](https://epidoc.stoa.org/) informs the distinction between visible and restored letters. [IIIF Presentation 3](https://iiif.io/api/presentation/3.0/) informs pixel targets. This local record is not a complete IIIF manifest. [Aeneas](https://doi.org/10.1038/s41586-025-09292-5) motivates presenting competing contextual parallels. No Aeneas or Ithaca weights, annotations or code were copied. A page OCR pipeline such as Kraken or eScriptorium would require independently segmented pages and transcription rights. It was not applied to these carved details.

Existing v1 gradient, language and counting routines were reused. [Pillow](https://github.com/python-pillow/Pillow/blob/13.0.0/LICENSE) 13.0.0 (MIT-CMU) provides image decoding, resizing, quarter turns, offset and blur. Python 3.12.16 standard library supplies parsing and statistics. Integration tests use Django 5.2.20, asgiref 3.13.0 and sqlparse 0.5.5 (BSD family) from the upstream releases. Node 24.24.0 runs UI unit checks. Optional Playwright 1.62.0 (Apache-2.0) needs a separately approved local browser. These dependencies are not bundled. No project-wide license is assigned. Operational publication, shared indexing, training and benchmark admission remain withheld. No affiliation or endorsement is implied.
