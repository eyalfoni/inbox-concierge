import json
import logging
import anthropic

from .base import LLMProvider, EmailData, BucketData, ClassificationResult

logger = logging.getLogger(__name__)


class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: str):
        self.client = anthropic.AsyncAnthropic(api_key=api_key)
        # Structured output supported: sonnet-4-5, opus-4-5, haiku-4-5
        self.model = "claude-sonnet-4-5-20250929"  # Fast
        # self.model = "claude-opus-4-5-20251101"  # Smartest

    async def classify_emails(
        self,
        emails: list[EmailData],
        buckets: list[BucketData],
    ) -> list[ClassificationResult]:
        if not emails or not buckets:
            return []

        # Build the bucket descriptions for the prompt
        bucket_descriptions = "\n".join(
            f"- {b.name} (ID: {b.id}): {b.description}"
            for b in buckets
        )

        # Build the emails list for the prompt
        emails_list = [
            {
                "thread_id": e.thread_id,
                "subject": e.subject,
                "snippet": e.snippet,
                "sender": e.sender_name or e.sender_email,
            }
            for e in emails
        ]

        prompt = f"""
        Classify each email into exactly one bucket based on subject, snippet, and sender.

        Buckets:
        {bucket_descriptions}

        Emails:
        {emails_list}
        """

        # Call Claude API with structured output (async)
        message = await self.client.beta.messages.create(
            model=self.model,
            max_tokens=4096,
            betas=["structured-outputs-2025-11-13"],
            messages=[
                {"role": "user", "content": prompt}
            ],
            output_format={
                "type": "json_schema",
                "schema": {
                    "type": "object",
                    "properties": {
                        "classifications": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "thread_id": {"type": "string"},
                                    "bucket_id": {"type": "integer"},
                                },
                                "required": ["thread_id", "bucket_id"],
                                "additionalProperties": False,
                            },
                        },
                    },
                    "required": ["classifications"],
                    "additionalProperties": False,
                },
            },
        )

        # Parse the structured JSON response
        try:
            response_text = message.content[0].text
            response_data = json.loads(response_text)
            classifications_data = response_data.get("classifications", [])

            if not isinstance(classifications_data, list):
                raise ValueError(f"Expected list, got {type(classifications_data)}")
        except (json.JSONDecodeError, KeyError, IndexError) as e:
            logger.error(f"Failed to parse Claude response: {e}", exc_info=True)
            raise ValueError(f"Invalid response format from Claude: {e}")

        results = []
        valid_bucket_ids = {b.id for b in buckets}

        for item in classifications_data:
            thread_id = item.get("thread_id")
            try:
                bucket_id = int(item.get("bucket_id"))
            except (TypeError, ValueError):
                logger.warning(f"Invalid bucket_id for thread {thread_id}: {item.get('bucket_id')}")
                continue

            if thread_id and bucket_id in valid_bucket_ids:
                results.append(
                    ClassificationResult(
                        thread_id=thread_id,
                        bucket_id=bucket_id,
                        confidence=1.0,
                    )
                )

        return results
