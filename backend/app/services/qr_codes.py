from io import BytesIO

import qrcode

from app.services.journey_service import parse_checkpoint_code


def checkpoint_payload(code: str) -> str:
    return f"AFCHK:{parse_checkpoint_code(code)}"


def qr_png(payload: str) -> bytes:
    image = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=2)
    image.add_data(payload)
    image.make(fit=True)
    rendered = image.make_image(fill_color="#111827", back_color="#ffffff")
    buffer = BytesIO()
    rendered.save(buffer, format="PNG")
    return buffer.getvalue()
