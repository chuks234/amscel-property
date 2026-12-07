from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible

@deconstructible
class PrivateCVStorage(FileSystemStorage):
    def __init__(self):
        super().__init__(location=settings.PRIVATE_CV_ROOT)
    def url(self, name):
        raise ValueError("Private documents have no public URL")
