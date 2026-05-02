from source.boot.config import CONF_IMAGE_SIZE, CONF_UPLOAD_DIR, CONF_UPLOAD_IMAGE_DIR, CONF_IMAGE_QUALITY
from coffeecode_uploader import Image, UploadedFile

from source.support.message import Message


class Upload:
    def __init__(self) -> None:
        self._message = Message()

    def message(self):
        return self._message

    def image(self, image, name, width = CONF_IMAGE_SIZE, month_year_path=True):
        upload = Image(CONF_UPLOAD_DIR, CONF_UPLOAD_IMAGE_DIR, month_year_path)
        if not image.content_type or image.content_type not in upload.is_allowed():
            self._message.error("Você não selecionou uma imagem válida")
            return None

        image = UploadedFile.from_fastapi(image)
        path = upload.upload(image, name, width, CONF_IMAGE_QUALITY)
        return path.replace("\\", "/").lstrip("./")

