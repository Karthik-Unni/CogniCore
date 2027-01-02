"""Exceptions raised by the world repository.

Each one also subclasses the built-in exception that was raised before it existed, so
callers that catch ``KeyError`` or ``ValueError`` keep working.
"""


class RepositoryError(Exception):
    """Base class of every exception in this module."""


class Conflict(RepositoryError, ValueError):
    """A caller attempted to overwrite a newer revision."""


class WorldNotFound(RepositoryError, KeyError):
    """No world is stored under the requested ID."""


class InvalidWorldState(RepositoryError, ValueError):
    """A stored snapshot or update is malformed or doesn't belong to its world."""
