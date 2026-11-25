"""Saves post photos to static/uploads/ on this computer."""
import uuid

from PIL import Image, UnidentifiedImageError

from db import ROOT
from services.interfaces import IImageStorage, ServiceError

UPLOADS = ROOT / 'static' / 'uploads'


class LocalImageStorage(IImageStorage):

    def __init__(self, folder=UPLOADS):
        self.folder = folder
        self.folder.mkdir(parents=True, exist_ok=True)

    def save(self, upload):
        try:
            Image.open(upload.stream).verify()   # is it a real image?
            upload.stream.seek(0)
            image = Image.open(upload.stream)
            if image.format not in ('PNG', 'JPEG'):
                raise ServiceError('Only PNG or JPEG images are allowed.')
            filename = uuid.uuid4().hex + ('.png' if image.format == 'PNG' else '.jpg')
            image.save(self.folder / filename, format=image.format)  # re-saving drops hidden metadata (like GPS)
            return filename
        except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
            raise ServiceError('Invalid image.')

    def delete(self, filename):
        if filename:
            (self.folder / filename).unlink(missing_ok=True)
