PLACEHOLDER_MARKERS = ["[", "]"]


def has_placeholder_text(text: str) -> bool:
    if not text:
        return False
    return all(marker in text for marker in PLACEHOLDER_MARKERS)
