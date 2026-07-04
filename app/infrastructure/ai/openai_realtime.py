from __future__ import annotations

import json
import urllib.error
import urllib.request
import uuid

from app.domain.domain_errors import AppError, ValidationError
from app.infrastructure.app_settings import Settings


def _multipart_body(fields: dict[str, str]) -> tuple[bytes, str]:
    boundary = "----lnv52" + uuid.uuid4().hex
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"))
        chunks.append(value.encode("utf-8"))
        chunks.append(b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


class OpenAIRealtimeClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def connect(self, browser_sdp: str, instructions: str, voice: str) -> str:
        if not self.settings.openai_api_key:
            raise AppError("MISSING_OPENAI_KEY", "OPENAI_API_KEY is missing", 500)
        if not browser_sdp.strip():
            raise ValidationError("Missing SDP offer")
        session_config = json.dumps({
            "type": "realtime",
            "model": "gpt-realtime",
            "instructions": instructions,
            "audio": {
                "input": {
                    "turn_detection": {"type": "server_vad"},
                    "transcription": {"model": "gpt-4o-mini-transcribe"},
                },
                "output": {"voice": voice},
            },
        })
        body, content_type = _multipart_body({"sdp": browser_sdp, "session": session_config})
        request = urllib.request.Request(
            "https://api.openai.com/v1/realtime/calls",
            data=body,
            method="POST",
            headers={"Authorization": f"Bearer {self.settings.openai_api_key}", "Content-Type": content_type},
        )
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                return response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise AppError("REALTIME_API_ERROR", f"Realtime API error: {detail}", 502) from exc
        except Exception as exc:
            raise AppError("REALTIME_CONNECTION_FAILED", f"Realtime connection failed: {exc}", 502) from exc
