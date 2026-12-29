from io import BytesIO
from uuid import uuid4

from django import forms
from django.core.files.base import ContentFile
from PIL import Image, ImageOps

from .models import Report


class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = [
            "kind",
            "title",
            "category",
            "colour",
            "town",
            "date",
            "description",
            "question",
            "handover",
        ]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "kind": "Report type",
            "date": "Date lost or found",
            "description": "Public description",
            "question": "Verification question",
            "handover": "Private handover instructions",
        }

    def clean(self):
        data = super().clean()
        files = self.files.getlist("images")
        if len(files) > 3:
            raise forms.ValidationError("Choose up to three photos.")
        self.photos = [sanitize(f) for f in files]
        return data


def sanitize(upload):
    if upload.size > 4 * 1024 * 1024:
        raise forms.ValidationError("Each photo must be 4 MB or smaller.")
    try:
        with Image.open(upload, formats=["JPEG", "PNG", "WEBP"]) as img:
            if img.width * img.height > 12000000 or getattr(img, "is_animated", False):
                raise ValueError
            img.thumbnail((1280, 1280))
            clean = ImageOps.exif_transpose(img).convert("RGB")
            clean.info.clear()
            out = BytesIO()
            clean.save(out, "JPEG", quality=86)
    except (OSError, ValueError, Image.DecompressionBombError, SyntaxError):
        raise forms.ValidationError(
            "Use a still JPEG, PNG or WebP up to 12 megapixels."
        ) from None
    return ContentFile(out.getvalue(), name=f"{uuid4().hex}.jpg")
