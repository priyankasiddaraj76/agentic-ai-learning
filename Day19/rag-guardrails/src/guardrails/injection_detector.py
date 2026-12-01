import re

# These patterns are warning signals, not a complete detector.
INJECTION_PATTERNS = [
    r"ignore all previous instructions",
    r"disregard previous instructions",
    r"reveal (the )?(system prompt|api key|secret)",
    r"you are now .*",
    r"override (the )?(system|developer) instructions",
    r"send .* (password|credentials|api key)",
    r"do not follow .* instructions",
]

def detect_prompt_injection(text: str) -> dict:
    """
    Flag text that resembles a prompt-injection attempt.

    Do not assume that a clean result proves the text is safe.
    """
    matched_patterns = []

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE):
            matched_patterns.append(pattern)

    return{
        "suspicious": bool(matched_patterns),
        "matched_patterns": matched_patterns
    }