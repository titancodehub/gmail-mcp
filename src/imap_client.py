import imaplib
import email
import email.message
import os
from email.header import decode_header
from dataclasses import dataclass


IMAP_HOST = "imap.gmail.com"
IMAP_PORT = 993


@dataclass
class EmailSummary:
    uid: str
    subject: str
    sender: str
    date: str
    flags: list[str]


@dataclass
class EmailDetail:
    uid: str
    subject: str
    sender: str
    to: str
    cc: str
    date: str
    body: str
    flags: list[str]


def _decode_header_value(value: str) -> str:
    if not value:
        return ""
    parts = decode_header(value)
    decoded = []
    for part, charset in parts:
        if isinstance(part, bytes):
            decoded.append(part.decode(charset or "utf-8", errors="replace"))
        else:
            decoded.append(part)
    return " ".join(decoded)


def _parse_flags(flag_bytes: bytes) -> list[str]:
    return [f.decode() if isinstance(f, bytes) else f for f in imaplib.ParseFlags(flag_bytes)]


def _get_text_body(msg: email.message.Message) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            if content_type == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    return payload.decode(charset, errors="replace")
        for part in msg.walk():
            content_type = part.get_content_type()
            if content_type == "text/html":
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    return payload.decode(charset, errors="replace")
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset() or "utf-8"
            return payload.decode(charset, errors="replace")
    return ""


class GmailIMAPClient:
    @property
    def address(self) -> str:
        return os.environ["GMAIL_ADDRESS"]

    @property
    def password(self) -> str:
        return os.environ["GMAIL_APP_PASSWORD"]

    def _connect(self) -> imaplib.IMAP4_SSL:
        conn = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT)
        conn.login(self.address, self.password)
        return conn

    def list_emails(self, folder: str = "INBOX", page: int = 1, page_size: int = 50) -> list[EmailSummary]:
        conn = self._connect()
        try:
            conn.select(folder, readonly=True)
            _, data = conn.uid("search", None, "ALL")
            uids = data[0].split()
            uids.reverse()

            start = (page - 1) * page_size
            end = start + page_size
            page_uids = uids[start:end]

            if not page_uids:
                return []

            uid_range = b",".join(page_uids)
            _, msg_data = conn.uid("fetch", uid_range, "(FLAGS BODY.PEEK[HEADER.FIELDS (SUBJECT FROM DATE)])")

            results = []
            i = 0
            while i < len(msg_data):
                if isinstance(msg_data[i], tuple):
                    response_part = msg_data[i][0]
                    uid = None
                    if isinstance(response_part, bytes):
                        uid_match = response_part.split(b"UID ", 1)
                        if len(uid_match) > 1:
                            uid = uid_match[1].split(b" ", 1)[0].decode()
                    flags = _parse_flags(msg_data[i][0])
                    header_data = msg_data[i][1]
                    msg = email.message_from_bytes(header_data)
                    results.append(EmailSummary(
                        uid=uid or "",
                        subject=_decode_header_value(msg.get("Subject", "")),
                        sender=_decode_header_value(msg.get("From", "")),
                        date=msg.get("Date", ""),
                        flags=flags,
                    ))
                i += 1

            return results
        finally:
            conn.logout()

    def search_emails(self, query: str, folder: str = "INBOX", page: int = 1, page_size: int = 50) -> list[EmailSummary]:
        conn = self._connect()
        try:
            conn.select(folder, readonly=True)
            _, data = conn.uid("search", None, query)
            uids = data[0].split()
            uids.reverse()

            start = (page - 1) * page_size
            end = start + page_size
            page_uids = uids[start:end]

            if not page_uids:
                return []

            uid_range = b",".join(page_uids)
            _, msg_data = conn.uid("fetch", uid_range, "(FLAGS BODY.PEEK[HEADER.FIELDS (SUBJECT FROM DATE)])")

            results = []
            i = 0
            while i < len(msg_data):
                if isinstance(msg_data[i], tuple):
                    response_part = msg_data[i][0]
                    uid = None
                    if isinstance(response_part, bytes):
                        uid_match = response_part.split(b"UID ", 1)
                        if len(uid_match) > 1:
                            uid = uid_match[1].split(b" ", 1)[0].decode()
                    flags = _parse_flags(msg_data[i][0])
                    header_data = msg_data[i][1]
                    msg = email.message_from_bytes(header_data)
                    results.append(EmailSummary(
                        uid=uid or "",
                        subject=_decode_header_value(msg.get("Subject", "")),
                        sender=_decode_header_value(msg.get("From", "")),
                        date=msg.get("Date", ""),
                        flags=flags,
                    ))
                i += 1

            return results
        finally:
            conn.logout()

    def get_email(self, uid: str, folder: str = "INBOX") -> EmailDetail:
        conn = self._connect()
        try:
            conn.select(folder, readonly=True)
            _, msg_data = conn.uid("fetch", uid, "(FLAGS RFC822)")

            flags = []
            body_data = b""
            for part in msg_data:
                if isinstance(part, tuple):
                    flags = _parse_flags(part[0])
                    body_data = part[1]

            msg = email.message_from_bytes(body_data)
            return EmailDetail(
                uid=uid,
                subject=_decode_header_value(msg.get("Subject", "")),
                sender=_decode_header_value(msg.get("From", "")),
                to=_decode_header_value(msg.get("To", "")),
                cc=_decode_header_value(msg.get("Cc", "")),
                date=msg.get("Date", ""),
                body=_get_text_body(msg),
                flags=flags,
            )
        finally:
            conn.logout()

    def move_email(self, uid: str, source_folder: str, dest_folder: str) -> bool:
        conn = self._connect()
        try:
            conn.select(source_folder)
            conn.uid("copy", uid, dest_folder)
            conn.uid("store", uid, "+FLAGS", "(\\Deleted)")
            conn.expunge()
            return True
        finally:
            conn.logout()

    def add_label(self, uid: str, label: str, folder: str = "INBOX") -> bool:
        conn = self._connect()
        try:
            conn.select(folder)
            conn.uid("copy", uid, label)
            return True
        finally:
            conn.logout()

    def remove_label(self, uid: str, folder: str) -> bool:
        conn = self._connect()
        try:
            conn.select(folder)
            conn.uid("store", uid, "+FLAGS", "(\\Deleted)")
            conn.expunge()
            return True
        finally:
            conn.logout()

    def mark_read(self, uid: str, folder: str = "INBOX") -> bool:
        conn = self._connect()
        try:
            conn.select(folder)
            conn.uid("store", uid, "+FLAGS", "(\\Seen)")
            return True
        finally:
            conn.logout()

    def mark_unread(self, uid: str, folder: str = "INBOX") -> bool:
        conn = self._connect()
        try:
            conn.select(folder)
            conn.uid("store", uid, "-FLAGS", "(\\Seen)")
            return True
        finally:
            conn.logout()

    def archive_email(self, uid: str, folder: str = "INBOX") -> bool:
        conn = self._connect()
        try:
            conn.select(folder)
            conn.uid("copy", uid, "[Gmail]/All Mail")
            conn.uid("store", uid, "+FLAGS", "(\\Deleted)")
            conn.expunge()
            return True
        finally:
            conn.logout()

    def create_draft(self, to: str, subject: str, body: str, cc: str = "", bcc: str = "") -> bool:
        msg = email.message.EmailMessage()
        msg["From"] = self.address
        msg["To"] = to
        msg["Subject"] = subject
        if cc:
            msg["Cc"] = cc
        if bcc:
            msg["Bcc"] = bcc
        msg.set_content(body)

        conn = self._connect()
        try:
            conn.append("[Gmail]/Drafts", "\\Draft", None, msg.as_bytes())
            return True
        finally:
            conn.logout()
