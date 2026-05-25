import asyncio
import functools
from typing import TypeVar, Callable, Any
from shared.logging.structured import get_logger

logger = get_logger(__name__)
F = TypeVar("F", bound=Callable[..., Any])


def with_retry(max_attempts: int = 3, base_delay: float = 1.0) -> Callable[[F], F]:
    """Retry async function with exponential backoff."""
    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            for attempt in range(1, max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as exc:
                    if attempt == max_attempts:
                        logger.error(
                            "Max retries reached",
                            function=func.__name__,
                            attempt=attempt,
                            error=str(exc),
                        )
                        raise
                    delay = base_delay * (2 ** (attempt - 1))
                    logger.warning(
                        "Retrying after error",
                        function=func.__name__,
                        attempt=attempt,
                        delay=delay,
                        error=str(exc),
                    )
                    await asyncio.sleep(delay)
        return wrapper  # type: ignore
    return decorator
