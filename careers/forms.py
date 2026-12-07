from django import forms

from .models import CareerApplication


class CareerApplicationForm(forms.ModelForm):

    class Meta:
        model = CareerApplication

        fields = [
            "name",
            "email",
            "phone",
            "address",
            "cv",
        ]

        widgets = {
            "name": forms.TextInput(
                attrs={
                    "placeholder": "Your full name",
                }
            ),

            "email": forms.EmailInput(
                attrs={
                    "placeholder": "Your email address",
                }
            ),

            "phone": forms.TextInput(
                attrs={
                    "placeholder": "Your phone number",
                }
            ),

            "address": forms.Textarea(
                attrs={
                    "placeholder": "Your address",
                    "rows": 3,
                }
            ),

            "cv": forms.ClearableFileInput(
                attrs={
                    "accept": ".pdf,.doc,.docx",
                }
            ),
        }

    def clean_cv(self):
        cv = self.cleaned_data.get("cv")

        if cv:
            allowed_extensions = [
                ".pdf",
                ".doc",
                ".docx",
            ]

            extension = cv.name.lower().rsplit(".", 1)[-1]

            if f".{extension}" not in allowed_extensions:
                raise forms.ValidationError(
                    "Please upload your CV as a PDF, DOC, or DOCX file."
                )

        if cv:
            if cv.size > 5 * 1024 * 1024:
                raise forms.ValidationError("CV must be no larger than 5 MB.")
            header = cv.read(8)
            cv.seek(0)
            if extension == "pdf" and not header.startswith(b"%PDF-"):
                raise forms.ValidationError("Invalid PDF file.")
            if extension == "doc" and header != bytes.fromhex("D0CF11E0A1B11AE1"):
                raise forms.ValidationError("Invalid DOC file.")
            if extension == "docx":
                import zipfile
                try:
                    with zipfile.ZipFile(cv) as archive:
                        if "word/document.xml" not in archive.namelist():
                            raise ValueError()
                        if sum(i.file_size for i in archive.infolist()) > 50 * 1024 * 1024:
                            raise ValueError()
                except (ValueError, zipfile.BadZipFile):
                    raise forms.ValidationError("Invalid DOCX file.")
                finally:
                    cv.seek(0)
        return cv