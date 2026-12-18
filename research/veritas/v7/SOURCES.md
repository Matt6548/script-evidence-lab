# Attribution, use and limitations

Internal scientific review. No distribution of a new dataset, images, descriptors, trained weights, visitor materials or software binaries. The project owner's software rights decision remains open. Rights of the releases, research inputs and installed dependencies must be assessed separately.

## Editorial source

J. M. Reynolds and J. B. Ward-Perkins, *Inscriptions of Roman Tripolitania*, enhanced electronic reissue by Gabriel Bodard and Charlotte Roueché (2009), ISBN 978-1-897747-23-0, King's College London. [Project backlink as specified in the XML](http://irt.kcl.ac.uk/) · [HTTPS publication](https://inslib.kcl.ac.uk/irt2009/) · [XML repository](https://inslib.kcl.ac.uk/irt2009/inscr/xmlrepo.html) · [experimental TEI P5 ZIP](https://inslib.kcl.ac.uk/irt2009/redist/inscr/irt2009-P5.zip). The legacy backlink is recorded as provenance only. The download uses HTTPS.

[Creative Commons Attribution 2.0 UK, England and Wales](https://creativecommons.org/licenses/by/2.0/uk/), checked against the pinned archive and member license references. Archive SHA-256 be938f3a2bcf81283bf45abf5e09121deac9b937918404dc411b1855fca76b27. Each private row retains its member name, label, license and XML digest. Preserve the attribution, backlink, license and change description with any permitted derivative.

Only editorial transcriptions are evaluated. No autopsy, images, translations or independent religious material. Single textType tags supply proxy labels. Remove expansion letters, abbreviation marks and glyph contents. Join direct edition blocks, decompose Unicode, retain uppercase A–Z strings and discard punctuation and layout. Local derivatives include masked ends and shuffled letters for controls. The strict intact subset overrepresents well-preserved inscriptions. The archive is an experimental encoding. The parser is specific to it and does not validate arbitrary TEI. The separation check covers simple string and trigram overlap, not all aliases or shared physical objects.

Reference-only [EDH](https://github.com/epigraphic-database-heidelberg/data/tree/45f166654ab4551a1954617a0df8e56fa7724ccb), Heidelberg Academy of Sciences and Humanities, CC BY-SA 4.0, transformations and file links in [V6](../v6/RIGHTS.md). [I.Sicily](../SOURCES.md), Jonathan Prag and collaborators, CC BY 4.0, used solely for detecting overlap. No pooling of sources for a released database. Local IDF, averages and the shuffle cutoff are reconstructed from fixed reference data. No neural model training, tuning on IRT, new persistent knowledge base or user data.

## Photography

The Metropolitan Museum of Art, New York · [Open Access](https://www.metmuseum.org/hubs/open-access) · [collection API](https://metmuseum.github.io/) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Require the public domain flag and an empty rightsAndReproduction field. Only official Met image URLs are selected. The private inventory stores the object API link, accession, museum credit line, image URLs, original file and pixel digests. Each selected object has two web-large JPEGs. Local changes are EXIF orientation, luminance, centered crop at 320 pixels square, synthetic rotation, block permutation and feature measurement. No endorsement or curatorial judgment implied. The old Met examples 322006, 322595, 324407, 327384, 544320 and 548476 are outside this range.

## Methods and installed libraries

- Phipson and Smyth (2010), [random permutation ranks](https://pubmed.ncbi.nlm.nih.gov/21044043/). The interior permutation gate uses a nonzero rank with conservative tie handling. True inscriptions need not be exchangeable. The rule is an experimental diagnostic.
- Lowe (2004), [Distinctive Image Features from Scale-Invariant Keypoints](https://www.cs.ubc.ca/~lowe/papers/ijcv04.pdf). Used the installed [OpenCV SIFT](https://github.com/opencv/opencv/tree/4.12.0/modules/features2d), Apache-2.0. The [Python wheel packaging](https://github.com/opencv/opencv-python) is MIT. Verified the wheel LICENSE.txt and LICENSE-3RD-PARTY.txt, which also lists other bundled software. No binaries copied.
- V5 matching and V6 retrieval reused in place. [NumPy](https://github.com/numpy/numpy/blob/v2.2.6/LICENSE.txt), [SciPy](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt) and [scikit-learn](https://github.com/scikit-learn/scikit-learn/blob/1.8.0/COPYING) use BSD-family terms. [Pillow](https://github.com/python-pillow/Pillow/blob/13.0.0/LICENSE) MIT-CMU, CPython PSF. No algorithm performance transferred from the literature.
