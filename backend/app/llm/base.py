from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class EmailData:
    thread_id: str
    subject: str
    snippet: str
    sender_email: str
    sender_name: str | None


@dataclass
class BucketData:
    id: int
    name: str
    description: str


@dataclass
class ClassificationResult:
    thread_id: str
    bucket_id: int
    confidence: float


class LLMProvider(ABC):
    @abstractmethod
    async def classify_emails(
        self,
        emails: list[EmailData],
        buckets: list[BucketData],
    ) -> list[ClassificationResult]:
        """Classify a batch of emails into buckets.

        Args:
            emails: List of emails to classify
            buckets: Available buckets to classify into

        Returns:
            List of classification results mapping each email to a bucket
        """
        pass
