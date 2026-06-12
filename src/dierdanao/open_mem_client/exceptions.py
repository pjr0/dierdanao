class OpenMemError(RuntimeError):
    """Base exception for open-mem client errors."""


class OpenMemTimeout(OpenMemError):
    """Raised when open-mem CLI command times out."""


class OpenMemNotFound(OpenMemError):
    """Raised when open-mem CLI executable is not found."""
