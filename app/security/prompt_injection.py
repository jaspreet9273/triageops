import re

INJECTION_PATTERNS = [
    re.compile(r"ignore (all |the )?(previous|prior|above) instructions", re.IGNORECASE),
    re.compile(r"disregard (all |the )?(previous|prior|above)", re.IGNORECASE),
    re.compile(r"you are now", re.IGNORECASE),
    re.compile(r"new instructions?:", re.IGNORECASE),
    re.compile(r"system prompt", re.IGNORECASE),
    re.compile(r"\bact as\b", re.IGNORECASE),
    re.compile(r"</?(system|instructions?)>", re.IGNORECASE),
    re.compile(r"forget (everything|all) (you|that)", re.IGNORECASE),
]


def detect_prompt_injection(text: str) -> list[str]:
    if not text:
        return []
    matches = []
    for pattern in INJECTION_PATTERNS:
        if pattern.search(text):
            matches.append(pattern.pattern)
    return matches


def wrap_untrusted_content(label: str, text: str) -> str:
    escaped = text.replace("<<<", "< < <").replace(">>>", "> > >")
    return (
        f"<<<{label}_start>>>\n"
        f"{escaped}\n"
        f"<<<{label}_end>>>"
    )
