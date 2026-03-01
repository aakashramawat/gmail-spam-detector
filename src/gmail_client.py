from __future__ import annotations

import base64
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional

from bs4 import BeautifulSoup
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]


@dataclass
class GmailMessage:
    message_id: str
    subject: str
    sender: str
    snippet: str
    body: str

    @property
    def full_text(self) -> str:
        return f"Subject: {self.subject}\nFrom: {self.sender}\n\n{self.body or self.snippet}".strip()


class GmailClient:
    def __init__(
        self,
        credentials_path: str = "credentials.json",
        token_path: str = "token.json",
    ) -> None:
        self.credentials_path = Path(credentials_path)
        self.token_path = Path(token_path)
        self.service = self._build_service()

    def _build_service(self):
        creds: Optional[Credentials] = None

        if self.token_path.exists():
            creds = Credentials.from_authorized_user_file(str(self.token_path), SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not self.credentials_path.exists():
                    raise FileNotFoundError(
                        f"Missing {self.credentials_path}. "
                        "Download OAuth client credentials from Google Cloud Console (Desktop App)."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(str(self.credentials_path), SCOPES)
                creds = flow.run_local_server(port=0)

            self.token_path.write_text(creds.to_json(), encoding="utf-8")

        return build("gmail", "v1", credentials=creds)

    def list_messages(self, query: str, max_results: int = 100) -> List[str]:
        ids: List[str] = []
        page_token = None

        while len(ids) < max_results:
            response = (
                self.service.users()
                .messages()
                .list(
                    userId="me",
                    q=query,
                    maxResults=min(500, max_results - len(ids)),
                    pageToken=page_token,
                )
                .execute()
            )
            page_messages = response.get("messages", [])
            ids.extend([m["id"] for m in page_messages])
            page_token = response.get("nextPageToken")
            if not page_token or not page_messages:
                break

        return ids[:max_results]

    def get_message(self, message_id: str) -> GmailMessage:
        msg = (
            self.service.users()
            .messages()
            .get(userId="me", id=message_id, format="full")
            .execute()
        )

        payload = msg.get("payload", {})
        headers = payload.get("headers", [])
        subject = self._extract_header(headers, "Subject")
        sender = self._extract_header(headers, "From")

        text_body, html_body = self._extract_parts(payload)
        if not text_body and html_body:
            text_body = BeautifulSoup(html_body, "html.parser").get_text(" ", strip=True)

        return GmailMessage(
            message_id=message_id,
            subject=subject,
            sender=sender,
            snippet=msg.get("snippet", ""),
            body=text_body.strip(),
        )

    def fetch_messages(self, query: str, max_results: int = 100) -> List[GmailMessage]:
        ids = self.list_messages(query=query, max_results=max_results)
        return [self.get_message(mid) for mid in ids]

    def ensure_label(self, label_name: str) -> str:
        existing = self.service.users().labels().list(userId="me").execute().get("labels", [])
        for label in existing:
            if label.get("name") == label_name:
                return label["id"]

        created = (
            self.service.users()
            .labels()
            .create(
                userId="me",
                body={
                    "name": label_name,
                    "labelListVisibility": "labelShow",
                    "messageListVisibility": "show",
                },
            )
            .execute()
        )
        return created["id"]

    def apply_labels(self, message_id: str, add_label_ids: Iterable[str], remove_label_ids: Iterable[str] | None = None) -> None:
        body = {
            "addLabelIds": list(add_label_ids),
            "removeLabelIds": list(remove_label_ids or []),
        }
        self.service.users().messages().modify(userId="me", id=message_id, body=body).execute()

    @staticmethod
    def _extract_header(headers: List[dict], name: str) -> str:
        for header in headers:
            if header.get("name", "").lower() == name.lower():
                return header.get("value", "")
        return ""

    @classmethod
    def _extract_parts(cls, payload: dict) -> tuple[str, str]:
        text_parts: List[str] = []
        html_parts: List[str] = []

        def walk(part: dict) -> None:
            mime_type = part.get("mimeType", "")
            body_data = part.get("body", {}).get("data")
            if body_data:
                decoded = cls._decode_base64url(body_data)
                if mime_type == "text/plain":
                    text_parts.append(decoded)
                elif mime_type == "text/html":
                    html_parts.append(decoded)

            for child in part.get("parts", []) or []:
                walk(child)

        walk(payload)

        return "\n".join(text_parts), "\n".join(html_parts)

    @staticmethod
    def _decode_base64url(data: str) -> str:
        padded = data + "=" * (-len(data) % 4)
        raw = base64.urlsafe_b64decode(padded)
        return raw.decode("utf-8", errors="ignore")
