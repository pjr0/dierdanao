import logging
import requests
import numpy as np
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential, before_log
from dierdanao.open_mem.config import Settings

logger = logging.getLogger("open_mem.embedding")


class _ShouldRetry(retry_if_exception_type):
    """Retry on network errors and server-side errors only.
    Client errors (4xx) must fail fast — they indicate bad input, not transient faults.
    """
    def __init__(self):
        super().__init__(
            (ConnectionError, requests.exceptions.ConnectionError,
             requests.exceptions.Timeout, requests.exceptions.ReadTimeout)
        )

    def __call__(self, exc):
        if isinstance(exc, requests.exceptions.HTTPError):
            status = exc.response.status_code if exc.response is not None else 0
            return 500 <= status < 600
        return super().__call__(exc)


@retry(
    retry=_ShouldRetry(),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, min=0.5, max=10),
    reraise=True,
    before=before_log(logger, logging.DEBUG),
)
def embed_text(text: str, settings: Settings | None = None) -> np.ndarray:
    if settings is None:
        settings = Settings()
    resp = requests.post(
        f"{settings.embedding_base_url.rstrip('/')}/embeddings",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.embedding_api_key}",
        },
        json={"input": text, "model": settings.embedding_model},
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    return np.array(data["data"][0]["embedding"], dtype=np.float32)


def get_embedding_dim(settings: Settings | None = None) -> int:
    vec = embed_text("test", settings)
    return vec.shape[0]
