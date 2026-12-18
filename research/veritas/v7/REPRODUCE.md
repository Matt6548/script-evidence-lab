# Reproduce the frozen V7 run

Bash, full Git checkout with LF endings, Linux x86-64 and Python 3.12.16. Begin at repository root. Use a new private directory outside Git. Do not distribute the input archives, cache or item-level output. Read [source notes](SOURCES.md) first.

~~~bash
set -eu
umask 077
D=$(mktemp -d)
export D OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python3.12 -m venv "$D/venv"
source "$D/venv/bin/activate"
python -m pip install numpy==2.2.6 scipy==1.17.0 scikit-learn==1.8.0 Pillow==13.0.0 opencv-python-headless==4.12.0.88
cd research/veritas/v7
sha256sum -c SHA256SUMS
python -B -m unittest -q
~~~

17 V7 tests include synthetic cases and prior recorded artifacts. The earlier 58 regression tests ran separately in the V6 environment (NumPy 2.3.5, no OpenCV required). An initial exploratory runtime combined OpenCV 4.12 with NumPy 2.3.5 beyond the wheel's declared range. Its scores were reproduced with a supported pair. Use 2.2.6 for V7. CPU timing files are from the supported run. Timing values vary. No clinical, historical or release certification follows from a test pass.

## New inputs and full scoring

Retrieve only from the named public sources. The Met endpoint is live and unversioned. A changed catalog field, photograph or availability may break the digest. Retain the private inventory to investigate and never replace failed cases to obtain matching scores. A changed cohort requires a new report. The fixed XML ZIP is checked before parsing. Subsequent scoring uses the offline cache.

~~~bash
curl --fail --location --proto '=https' --proto-redir '=https' https://inslib.kcl.ac.uk/irt2009/redist/inscr/irt2009-P5.zip -o "$D/irt.zip"
python -B met.py "$D/met"
python -B external.py "$D/irt.zip" "$D/run"
python -B orientation.py "$D/met" "$D/run"
python -B verify.py "$D/run"
~~~

The verifier checks aggregate tables, private row hashes, photo uniqueness, gallery membership, label counts, V6 reference score parity and all decision thresholds. It needs no external service. Repeated execution of the following commands on the same pinned inputs must produce identical scores.

~~~bash
python -B external.py "$D/irt.zip" "$D/replay"
python -B orientation.py "$D/met" "$D/replay"
python -B verify.py "$D/replay"
for f in text.json vision.json text-private.json vision-private.json photos-private.json; do
    cmp "$D/run/$f" "$D/replay/$f"
done
~~~

The supported run and fresh checkout reproduced five files byte for byte. The two CPU time arrays report median and 95th percentile in milliseconds. They are excluded from replay comparisons. Rates in the summary tables contain numerator, denominator and descriptive Wilson interval. Undefined intervals are null. Mean recall counts abstentions as misses. The private text file includes scholarly derivatives and artificial controls are represented by scores keyed by transformation. XML labels never enter scoring. The visual matrix includes deterministic restrictions of view scores for source-absent probes. Query timers include all baselines for text and exclude precomputed gallery descriptors for images.

## Optional educational content audit

Use the actual private copies and absolute path variables HOST_ZIP (#24), PRIVATE_LESSON and CANDIDATE (#27). This optional audit is independent of V7 research inputs and requires only Python's standard library.

~~~bash
python -BS preview7.py "$HOST_ZIP" "$PRIVATE_LESSON" "$CANDIDATE"
~~~

| Input | SHA-256 |
| --- | --- |
| ASTRA #24 host ZIP | 10df2f35ab0c75928288fe7c44220da7f5e4256eb0f303b06b90b5f88fdd1ba8 |
| ASTRA #27 candidate | 912370aaec9d1cbb4bbd0899afa12dfe2ad82d4192008769389736eaba1bf967 |
| Private lesson | 835cf4cc7083894d1d6fec608adf3da6b1cf3b58e4e334642d564eceed6cc2ec |

The checker deliberately rejects different bytes. The V3 educational counts are independent of the V7 experiments. Do not add these research files, checks, caches or lesson to the hosting tree.


The independent static content check above supplements the engineering audit. In a separate #27 checkout at 33d13ade3f792625ce82b2f928cc47aef7f03d80 run the following without any provider commands.

~~~bash
python -BS -m checks.v7.audit "$HOST_ZIP" "$CANDIDATE"
sha256sum checks/v7/assets.json docs/v7/review.json
~~~

Verified config SHA-256 7f54b58223c2f9fd5cf5884d14361a561d84e8f1b83613ff714e5066d8183a94 and review SHA-256 2c15dd7c4d4e26225b7f748bdc9d21ed26dc0cc506da462e4064feb168ccafd1. No browser or provider test by VERITAS.
