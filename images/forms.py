import requests

from urllib.parse import urlparse

from django import forms
from django.core.files.base import ContentFile
from django.utils.text import slugify

from .models import Image


class ImageCreateForm(forms.ModelForm):
    class Meta:
        model = Image
        fields = ["title", "url", "description"]
        widgets = {
            "url": forms.HiddenInput,
        }

    def clean_url(self):
        url = self.cleaned_data["url"]
        valid_extensions = ["jpg", "jpeg", "png"]

        path = urlparse(url).path
        extension = path.rsplit(".", 1)[-1].lower()

        if extension not in valid_extensions:
            raise forms.ValidationError(
                "The given URL does not match valid image extensions."
            )

        return url

    def save(self, force_insert=False, force_update=False, commit=True):
        image = super().save(commit=False)

        image_url = self.cleaned_data["url"]
        image_name = (
            f"{slugify(image.title)}."
            f'{urlparse(image_url).path.rsplit(".", 1)[-1].lower()}'
        )

        # Download image from the given URL
        response = requests.get(
            image_url,
            headers={
                "User-Agent": (
                    "Bookmarks/1.0 " "(Django image bookmarking application)"
                )
            },
            timeout=15,
        )
        response.raise_for_status()

        image.image.save(image_name, ContentFile(response.content), save=False)

        if commit:
            image.save()

        return image
