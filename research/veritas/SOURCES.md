# Source register · 13 December 2026

These are public scholarly sources. The adaptations below retain their source licenses. Data reuse attribution travels with exports, including derived examples in results. No image of a Sicilian object, translation, user upload or third-party executable is bundled. Original VERITAS software remains subject to the repository owner's license decision. No project-wide software license is granted here.

## Sicily

Jonathan Prag, Alex Antoniou, James Chartrand, Alessia Coccato, Robert Crellin, Ilenia Gradante, Valentina Mignosa, Simona Stoyanova and Sophia Topf Aguiar De Medeiros. *I.Sicily: Inscriptions of Ancient Sicily*, University of Oxford and collaborators, [archive DOI](https://doi.org/10.5281/zenodo.2556743). [Citation metadata](https://github.com/ISicily/ISicily/blob/5eb03dc9f7e712853b8539ad0f0b37c4fd37f788/CITATION.cff) · [license](https://github.com/ISicily/ISicily/blob/5eb03dc9f7e712853b8539ad0f0b37c4fd37f788/licence.txt) · [reuse guidance](https://isicily.org/how-to/). The exact snapshot is the Git revision below. Each XML record must also declare [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The 122 adapted records in data/sicily and their reproduced text excerpts use CC BY 4.0. Retain the record URL, editor details and this change notice. Attribution implies no endorsement.

Only one primary EpiDoc edition and one function tag are allowed per record. Select Latin and Greek material with a restricted element whitelist. Exclude unclear readings, competing readings, deletions and unhandled markup. Remove expansion letters, glyph tags and abbreviation markers. Join lines, decompose Unicode, retain letters and uppercase. Strip boundaries, numerals encoded as digits, punctuation, accents and formatting. These changes lose information, including potential distinctions between letters. All texts are editorial representations. No claim of autopsy or complete EpiDoc schema validation. Sacred references can occur in historical dedications and funerary formulas. No scripture corpus, fictional text or doctrinal interpretation is combined with them.

Keep 12–200 normalized characters. For the separate loss set allow one internal supplied lost span of one or two letters or one explicitly sized loss. Hide the editorial proposal from the method. All 11 selected cases contain proposals. Retain source file digest, IDs, editor fields and canonical revision URL. The source SHA-256 covers original XML bytes. The original primary edition at that revision is authoritative for any reading.

Group by language, broad function and loss status. Within each group order by SHA-256 of veritas-1 followed by a colon and ID. Prioritize smaller intact groups, then damaged groups. Greedily reject shared external identifiers or repository/inventory keys, substring matches and trigram-set Jaccard of at least .50 against any retained item. Cap intact strata at 36 and loss strata at three. Every third retained intact item starting at offset zero goes to test. These checks reduce known duplication. Unknown object relationships, missing catalog numbers and formula families can still cross splits. Two direct XML checks are fixtures in test_core.py. Review by an epigrapher remains pending.

## KMNIST

“KMNIST Dataset” (created by CODH), adapted from “Kuzushiji Dataset” (created by NIJL and others), [doi:10.20676/00000341](https://doi.org/10.20676/00000341). See Clanuwat et al., [Deep Learning for Classical Japanese Literature](https://arxiv.org/abs/1812.01718), 2018. [Source and licensing statement](https://github.com/rois-codh/kmnist/tree/eb78dc13345cb00a9ced461e9be277f845534dff#license) · [plate](https://github.com/rois-codh/kmnist/blob/eb78dc13345cb00a9ced461e9be277f845534dff/images/kmnist_examples.png). The 290 adapted masks in data/kmnist and any redistributed adaptations of these images are under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Preserve attribution, changes and ShareAlike when redistributing adaptations.

Original PNG SHA-256 is 6b5bee58fa1272f2647f4b24534eae993d38fef531deb3fa5203cafceb139f1e. Exclude the modern first column. Use a 30 by 10 lattice starting at pixel (34,4), pitch 28 in both directions, estimated from plate margins and ink projections. Convert to grayscale and threshold at 128. Encode row-major binary pixels in 196 hex digits with leading zeroes. The mask SHA-256 covers the 784 ASCII binary digits. The label is the source row. These are presentation crops. Edges can contain clipping or adjacent ink. No original book, character position or writer key is established. This is neither the official KMNIST split nor an estimate of generalization across writers.

Within each row use the same seeded ID ordering. Reject binary Jaccard distance below .18 against any retained mask. Columns 16 and 20 (zero-based after excluding the modern column) were identical in all ten rows. Keep one copy per row and take every third retained mask from offset zero for test. Independent manuscript-level evaluation requires a different source.

## Rebuild from public sources

Optional. Requires Git and Pillow 13.0.0 for the PNG step only. Use clean checkouts with original LF bytes. Run from research/veritas. Do not feed arbitrary user XML to this offline builder.

```sh
work=$(mktemp -d)
git -c core.autocrlf=false clone https://github.com/ISicily/ISicily.git "$work/sic"
git -C "$work/sic" -c core.autocrlf=false checkout --detach 5eb03dc9f7e712853b8539ad0f0b37c4fd37f788
git -c core.autocrlf=false clone https://github.com/rois-codh/kmnist.git "$work/km"
git -C "$work/km" -c core.autocrlf=false checkout --detach eb78dc13345cb00a9ced461e9be277f845534dff
python -B build.py "$work/sic" "$work/km"
python -B evaluate.py
sha256sum -c SHA256SUMS
```

SHA256SUMS pins the adapted files and results. The derived data are frozen for this pilot. Changes require a new revision, disclosure and fresh evaluation. The controls are locally generated synthetic probes or reference self-queries. No attribution to an ancient author is made for generated queries or machine completions.
