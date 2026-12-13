import json
from io import BytesIO
from urllib.parse import urlsplit

from django import forms
from django.conf import settings
from PIL import Image, ImageOps

from preview.protocol import unique

from .models import Record


class Upload(forms.ModelForm):
    asset = forms.FileField(
        widget=forms.FileInput(attrs={"accept": ".jpg,.jpeg,.png,.txt,.pdf"})
    )
    source = forms.URLField(required=False, assume_scheme="https", max_length=500)

    class Meta:
        model = Record
        fields = ("title", "asset", "source", "rights", "synthetic")

    def clean_source(self):
        url = self.cleaned_data["source"]
        if url and urlsplit(url).scheme != "https":
            raise forms.ValidationError("HTTPS")
        return url

    def clean_asset(self):
        file = self.cleaned_data["asset"]
        if file.size > settings.MAX_ASSET:
            raise forms.ValidationError("≤ 5 MiB")
        data = file.read()
        ext = file.name.rsplit(".", 1)[-1].lower()
        preview = None
        try:
            if ext == "txt":
                if "\x00" in data.decode("utf8"):
                    raise ValueError
            elif ext == "pdf":
                # Opaque attachments only. No inline PDF processing.
                if not (data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF")):
                    raise ValueError
            else:
                with Image.open(BytesIO(data), formats=["JPEG", "PNG"]) as im:
                    if (
                        ext not in {"PNG": ["png"], "JPEG": ["jpg", "jpeg"]}[im.format]
                        or im.width * im.height > 12000000
                        or im.is_animated
                    ):
                        raise ValueError
                    im.load()
                    im.thumbnail((1800, 1800))
                    out = BytesIO()
                    clean = ImageOps.exif_transpose(im).convert("RGB")
                    clean.info.clear()
                    clean.save(out, "JPEG", quality=90)
                    preview = out.getvalue()
        except (
            ValueError,
            OSError,
            Image.DecompressionBombError,
            SyntaxError,
            OverflowError,
        ) as exc:
            raise forms.ValidationError("JPEG / PNG ≤ 12 MP · PDF · UTF-8 TXT") from exc
        return data, ext, preview


class Note(forms.Form):
    observation = forms.CharField(max_length=2500, widget=forms.Textarea)
    interpretation = forms.CharField(
        required=False, max_length=2000, widget=forms.Textarea
    )
    alternative = forms.CharField(
        required=False, max_length=2000, widget=forms.Textarea
    )
    counterevidence = forms.CharField(
        required=False, max_length=2000, widget=forms.Textarea
    )
    citation = forms.CharField(max_length=500)


class Review(forms.Form):
    verdict = forms.ChoiceField(
        choices=[(x, x) for x in ("revise", "support", "uncertain")]
    )
    comment = forms.CharField(max_length=2000, widget=forms.Textarea)


class Permissions(forms.Form):
    public_consent = forms.BooleanField(required=False)
    training_consent = forms.BooleanField(required=False)


class Invite(forms.Form):
    username = forms.CharField(max_length=150)


class Run(forms.Form):
    payload = forms.CharField(max_length=24000, widget=forms.Textarea)

    def clean_payload(self):
        raw = self.cleaned_data["payload"]
        try:
            d = json.loads(raw, object_pairs_hook=unique)
            required = {
                "schema",
                "input_sha256",
                "method",
                "version",
                "preprocessing",
                "parameters",
                "seed",
                "observations",
                "hypotheses",
                "limitations",
                "evidence",
            }
            if (
                not isinstance(d, dict)
                or set(d) != required
                or d["schema"] != "sel.run.v1"
            ):
                raise ValueError
            for k in ("method", "version", "input_sha256", "limitations"):
                if not isinstance(d[k], str) or not d[k].strip():
                    raise ValueError
            for k in ("preprocessing", "observations", "hypotheses", "evidence"):
                if not isinstance(d[k], list) or not all(
                    isinstance(x, str) and x.strip() for x in d[k]
                ):
                    raise ValueError
            if (
                not d["evidence"]
                or not isinstance(d["parameters"], dict)
                or type(d["seed"]) is not int
            ):
                raise ValueError
            json.dumps(d, allow_nan=False, ensure_ascii=False).encode()
        except (ValueError, RecursionError, TypeError) as exc:
            raise forms.ValidationError("sel.run.v1") from exc
        return d
