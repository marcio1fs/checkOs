from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_UPLOADS = {
    "image/jpeg": (".jpg", lambda data: data.startswith(b"\xff\xd8\xff")),
    "image/png": (".png", lambda data: data.startswith(b"\x89PNG\r\n\x1a\n")),
    "image/webp": (".webp", lambda data: data.startswith(b"RIFF") and data[8:12] == b"WEBP"),
    "application/pdf": (".pdf", lambda data: data.startswith(b"%PDF-")),
}
ALLOWED_SIGNATURES = {"image/jpeg", "image/png", "image/webp"}


async def save_upload(
    file: UploadFile,
    destination: Path,
    *,
    allowed_types: set[str] | None = None,
) -> tuple[Path, str]:
    content_type = file.content_type or ""
    allowed = allowed_types if allowed_types is not None else set(ALLOWED_UPLOADS)
    if content_type not in allowed:
        raise HTTPException(status_code=415, detail="Tipo de arquivo não permitido")

    extension, validate_signature = ALLOWED_UPLOADS[content_type]
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / f"{uuid4().hex}{extension}"
    total = 0
    header = bytearray()
    complete = False
    try:
        with path.open("wb") as saved:
            while chunk := await file.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_UPLOAD_BYTES:
                    raise HTTPException(status_code=413, detail="Arquivo excede o limite de 10 MB")
                if len(header) < 12:
                    header.extend(chunk[: 12 - len(header)])
                saved.write(chunk)
        if total == 0 or not validate_signature(header):
            raise HTTPException(status_code=415, detail="Conteúdo do arquivo não corresponde ao tipo declarado")
        complete = True
    finally:
        if not complete:
            path.unlink(missing_ok=True)
        await file.close()
    return path, content_type


def safe_original_filename(filename: str | None) -> str:
    return Path(filename or "upload").name.replace("\x00", "")[:255] or "upload"
