import logging
from datetime import datetime
from typing import Optional
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import BatchHttpRequest
from sqlalchemy.orm import Session

from app.models import OAuthToken, EmailCache
from app.services.auth import refresh_access_token
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

BATCH_SIZE = 15  # Small batches to avoid Gmail concurrent request limits


def get_gmail_service(db: Session, user_id: int):
    """Get an authenticated Gmail API service for a user."""
    oauth_token = db.query(OAuthToken).filter(OAuthToken.user_id == user_id).first()

    if not oauth_token:
        raise ValueError("No OAuth token found for user")

    credentials = Credentials(
        token=oauth_token.access_token,
        refresh_token=oauth_token.refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
    )

    return build("gmail", "v1", credentials=credentials)


async def refresh_user_token_if_needed(db: Session, user_id: int) -> bool:
    """Check and refresh token if expired. Returns True if token is valid."""
    oauth_token = db.query(OAuthToken).filter(OAuthToken.user_id == user_id).first()

    if not oauth_token:
        logger.warning(f"No OAuth token found for user {user_id}")
        return False

    # Check if expired (with 5 min buffer)
    from datetime import timedelta
    if oauth_token.expires_at < datetime.utcnow() + timedelta(minutes=5):
        logger.info(f"Refreshing expired token for user {user_id}")
        try:
            token_data = await refresh_access_token(oauth_token.refresh_token)
            oauth_token.access_token = token_data["access_token"]
            oauth_token.expires_at = datetime.utcnow() + timedelta(seconds=token_data.get("expires_in", 3600))
            db.commit()
            logger.info(f"Token refreshed successfully for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to refresh token for user {user_id}: {e}", exc_info=True)
            return False

    return True


def fetch_threads(db: Session, user_id: int, max_results: int = 200) -> list[dict]:
    """Fetch email threads from Gmail."""
    service = get_gmail_service(db, user_id)

    threads = []
    page_token = None

    while len(threads) < max_results:
        results = service.users().threads().list(
            userId="me",
            maxResults=min(100, max_results - len(threads)),  # API max is 100 per request
            pageToken=page_token,
        ).execute()

        threads.extend(results.get("threads", []))
        page_token = results.get("nextPageToken")

        if not page_token:
            break

    return threads[:max_results]


def get_thread_details(db: Session, user_id: int, thread_id: str) -> dict:
    """Get details for a specific thread."""
    service = get_gmail_service(db, user_id)

    thread = service.users().threads().get(
        userId="me",
        id=thread_id,
        format="metadata",
        metadataHeaders=["Subject", "From", "Date"],
    ).execute()

    return thread


def parse_thread_metadata(thread: dict) -> dict:
    """Parse thread metadata into a clean format."""
    messages = thread.get("messages", [])
    if not messages:
        return None

    # Get the first message for thread metadata
    first_message = messages[0]
    headers = {h["name"]: h["value"] for h in first_message.get("payload", {}).get("headers", [])}

    # Parse sender
    from_header = headers.get("From", "")
    sender_name = ""
    sender_email = from_header

    if "<" in from_header and ">" in from_header:
        sender_name = from_header.split("<")[0].strip().strip('"')
        sender_email = from_header.split("<")[1].split(">")[0]

    # Parse date
    date_str = headers.get("Date", "")
    received_at = None
    try:
        from email.utils import parsedate_to_datetime
        received_at = parsedate_to_datetime(date_str)
    except Exception:
        pass

    return {
        "thread_id": thread["id"],
        "subject": headers.get("Subject", "(no subject)"),
        "snippet": thread.get("snippet", ""),
        "sender_email": sender_email,
        "sender_name": sender_name,
        "received_at": received_at,
        "message_count": len(messages),
    }


def fetch_and_cache_emails(db: Session, user_id: int, max_results: int = 200) -> list[dict]:
    """Fetch NEW emails from Gmail incrementally, cache them, and return all cached emails.

    Uses Gmail's `after:` query to only fetch threads newer than our most recent cached email.
    Fetches thread details in parallel for performance.
    """
    logger.info(f"Starting email fetch for user {user_id}")
    service = get_gmail_service(db, user_id)

    # Get the most recent cached email's date
    most_recent = db.query(EmailCache).filter(
        EmailCache.user_id == user_id
    ).order_by(EmailCache.received_at.desc()).first()

    # Build query - fetch only emails after our most recent one
    query = None
    if most_recent and most_recent.received_at:
        # Use epoch timestamp (subtract 1 day buffer for timezone/edge cases)
        epoch = int(most_recent.received_at.timestamp()) - 86400
        query = f"after:{epoch}"
        logger.info(f"Incremental fetch: looking for emails after {most_recent.received_at}")
    else:
        logger.info("First fetch: no cached emails, fetching all")

    # Get existing thread IDs to avoid duplicates
    existing_thread_ids = set(
        row[0] for row in db.query(EmailCache.thread_id).filter(
            EmailCache.user_id == user_id
        ).all()
    )
    logger.info(f"Found {len(existing_thread_ids)} existing cached emails")

    # Step 1: Collect all new thread IDs (paginated, sequential)
    new_thread_ids = []
    page_token = None
    pages_fetched = 0

    while True:
        list_params = {
            "userId": "me",
            "maxResults": min(100, max_results),
            "pageToken": page_token,
        }
        if query:
            list_params["q"] = query

        results = service.users().threads().list(**list_params).execute()
        threads = results.get("threads", [])
        pages_fetched += 1

        if not threads:
            logger.info(f"No more threads to fetch (page {pages_fetched})")
            break

        # Filter to only new threads
        for thread_info in threads:
            thread_id = thread_info["id"]
            if thread_id not in existing_thread_ids:
                new_thread_ids.append(thread_id)

        logger.info(f"Page {pages_fetched}: found {len(threads)} threads, {len(new_thread_ids)} new so far")

        # Stop conditions
        if not results.get("nextPageToken"):
            break
        if len(new_thread_ids) >= max_results:
            new_thread_ids = new_thread_ids[:max_results]
            logger.info(f"Reached max_results limit ({max_results})")
            break

        page_token = results.get("nextPageToken")

    if not new_thread_ids:
        logger.info("No new threads to fetch")
    else:
        logger.info(f"Fetching details for {len(new_thread_ids)} new threads using batch API...")

        # Step 2: Fetch thread details using Gmail batch API
        thread_metadata = {}

        def handle_thread_response(request_id, response, exception):
            if exception:
                logger.error(f"Error in batch request {request_id}: {exception}")
                return
            metadata = parse_thread_metadata(response)
            if metadata:
                thread_metadata[metadata["thread_id"]] = metadata

        # Process in batches
        for i in range(0, len(new_thread_ids), BATCH_SIZE):
            batch_ids = new_thread_ids[i:i + BATCH_SIZE]
            batch_num = (i // BATCH_SIZE) + 1
            total_batches = (len(new_thread_ids) + BATCH_SIZE - 1) // BATCH_SIZE

            logger.info(f"Batch {batch_num}/{total_batches}: fetching {len(batch_ids)} threads")

            batch = service.new_batch_http_request(callback=handle_thread_response)
            for thread_id in batch_ids:
                batch.add(
                    service.users().threads().get(
                        userId="me",
                        id=thread_id,
                        format="metadata",
                        metadataHeaders=["Subject", "From", "Date"],
                    ),
                    request_id=thread_id,
                )
            batch.execute()

        # Cache all fetched metadata
        new_emails_count = 0
        for metadata in thread_metadata.values():
            email_cache = EmailCache(
                thread_id=metadata["thread_id"],
                user_id=user_id,
                subject=metadata["subject"],
                snippet=metadata["snippet"],
                sender_email=metadata["sender_email"],
                sender_name=metadata["sender_name"],
                received_at=metadata["received_at"],
            )
            db.add(email_cache)
            new_emails_count += 1

        db.commit()
        logger.info(f"Fetch complete: {new_emails_count} new emails cached")

    # Return all cached emails (including newly fetched)
    all_cached = db.query(EmailCache).filter(
        EmailCache.user_id == user_id
    ).order_by(EmailCache.received_at.desc()).all()

    logger.info(f"Returning {len(all_cached)} total cached emails for user {user_id}")

    return [
        {
            "thread_id": e.thread_id,
            "subject": e.subject,
            "snippet": e.snippet,
            "sender_email": e.sender_email,
            "sender_name": e.sender_name,
            "received_at": e.received_at.isoformat() if e.received_at else None,
        }
        for e in all_cached
    ]
