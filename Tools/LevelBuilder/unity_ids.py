"""Stable IDs for the files the level builder writes.

Every ID is derived from a name, so running the builder again produces the
same IDs and the same files, and git only shows real changes.
"""
import hashlib


def internal_id(name):
    """A sprite's 64-bit internal ID (its fileID in references), from its qualified name."""
    value = int.from_bytes(hashlib.sha1(name.encode()).digest()[:8], "big", signed=True)
    return value or 1


def sprite_id(iid):
    """The spriteID Unity writes beside an internal ID: the ID in reversed hex, then a fixed suffix."""
    return ("%016x" % (iid & (2 ** 64 - 1)))[::-1] + "0800000000000000"


def new_guid(name):
    """A 32-hex-digit asset guid from a path or name."""
    return hashlib.md5(("cloudquest/" + name).encode()).hexdigest()


def file_id(*parts):
    """A positive 63-bit local fileID for an object inside a scene or prefab."""
    value = int.from_bytes(hashlib.sha1("/".join(str(p) for p in parts).encode()).digest()[:8], "big")
    return (value & (2 ** 62 - 1)) or 1
