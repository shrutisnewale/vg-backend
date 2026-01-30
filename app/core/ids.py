from __future__ import annotations

from bson import ObjectId


def oid(s: str) -> ObjectId:
    """Parse a string into an ObjectId with a clear error message."""
    try:
        return ObjectId(s)
    except Exception as e:
        raise ValueError(f'Invalid id: {s}') from e


def oid_str(x: ObjectId | str) -> str:
    return str(x)
