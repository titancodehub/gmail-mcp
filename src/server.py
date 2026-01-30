import json
import logging
import sys
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from src.imap_client import GmailIMAPClient

load_dotenv()

logging.basicConfig(level=logging.INFO, stream=sys.stderr)
logger = logging.getLogger("gmail-mcp")

mcp = FastMCP("gmail-mcp")
client = GmailIMAPClient()

logger.info("gmail-mcp server started")
logger.info("GMAIL_ADDRESS loaded: %s", "yes" if client.address else "no")


@mcp.tool()
def list_emails(folder: str = "INBOX", page: int = 1, page_size: int = 50) -> str:
    logger.info("list_emails folder=%s page=%d page_size=%d", folder, page, page_size)
    results = client.list_emails(folder, page, page_size)
    logger.info("list_emails returned %d emails", len(results))
    return json.dumps([r.__dict__ for r in results], indent=2)


@mcp.tool()
def search_emails(query: str, folder: str = "INBOX", page: int = 1, page_size: int = 50) -> str:
    logger.info("search_emails query=%s folder=%s page=%d", query, folder, page)
    results = client.search_emails(query, folder, page, page_size)
    logger.info("search_emails returned %d emails", len(results))
    return json.dumps([r.__dict__ for r in results], indent=2)


@mcp.tool()
def get_email(uid: str, folder: str = "INBOX") -> str:
    logger.info("get_email uid=%s folder=%s", uid, folder)
    result = client.get_email(uid, folder)
    logger.info("get_email success subject=%s", result.subject)
    return json.dumps(result.__dict__, indent=2)


@mcp.tool()
def create_draft(to: str, subject: str, body: str, cc: str = "", bcc: str = "") -> str:
    logger.info("create_draft to=%s subject=%s", to, subject)
    client.create_draft(to, subject, body, cc, bcc)
    logger.info("create_draft success")
    return "Draft created"


@mcp.tool()
def move_email(uid: str, source_folder: str, dest_folder: str) -> str:
    logger.info("move_email uid=%s %s -> %s", uid, source_folder, dest_folder)
    client.move_email(uid, source_folder, dest_folder)
    logger.info("move_email success")
    return f"Moved to {dest_folder}"


@mcp.tool()
def add_label(uid: str, label: str, folder: str = "INBOX") -> str:
    logger.info("add_label uid=%s label=%s folder=%s", uid, label, folder)
    client.add_label(uid, label, folder)
    logger.info("add_label success")
    return f"Label '{label}' added"


@mcp.tool()
def remove_label(uid: str, folder: str) -> str:
    logger.info("remove_label uid=%s folder=%s", uid, folder)
    client.remove_label(uid, folder)
    logger.info("remove_label success")
    return f"Removed from '{folder}'"


@mcp.tool()
def mark_read(uid: str, folder: str = "INBOX") -> str:
    logger.info("mark_read uid=%s folder=%s", uid, folder)
    client.mark_read(uid, folder)
    logger.info("mark_read success")
    return "Marked as read"


@mcp.tool()
def mark_unread(uid: str, folder: str = "INBOX") -> str:
    logger.info("mark_unread uid=%s folder=%s", uid, folder)
    client.mark_unread(uid, folder)
    logger.info("mark_unread success")
    return "Marked as unread"


@mcp.tool()
def archive_email(uid: str, folder: str = "INBOX") -> str:
    logger.info("archive_email uid=%s folder=%s", uid, folder)
    client.archive_email(uid, folder)
    logger.info("archive_email success")
    return "Archived"


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
