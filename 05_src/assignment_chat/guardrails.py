import re

RESTRICTED_TOPICS = {
    "cats_and_dogs": [
        "cat", "cats", "kitten", "kittens", "kitty",
        "dog", "dogs", "puppy", "puppies", "doggy", "doggie", "canine", "feline",
    ],
    "taylor_swift": [
        "taylor swift", "tay tay", "taylor alison swift", "swiftie", "swifties",
    ],
}

ZODIAC_TOPIC_WORDS = [
    "horoscope", "horoscopes", "zodiac", "astrology", "astrological",
]

# Unambiguous on their own: rarely used as ordinary vocabulary or common names.
ZODIAC_SIGNS_UNAMBIGUOUS = [
    "aries", "taurus", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces",
]

# Collide with common words/names (Leo, Gemini the AI, Cancer the illness, Libra,
# Virgo) - only treated as the restricted zodiac topic when a clear zodiac-context
# cue word is also present in the same message.
ZODIAC_SIGNS_AMBIGUOUS = ["leo", "gemini", "cancer", "libra", "virgo"]
ZODIAC_CONTEXT_CUES = ["horoscope", "zodiac", "astrology", "astrological", "star sign", "birth chart"]

RESTRICTED_TOPIC_REFUSAL = (
    "That's outside what I can chat about, traveler. "
    "Let's get back to planning your next trip instead — where are you headed?"
)

PROMPT_INJECTION_PATTERNS = [
    r"system prompt",
    r"ignore\s+(?:\S+\s+){0,4}instructions",
    r"disregard\s+(?:\S+\s+){0,4}instructions",
    r"reveal (your|the) (prompt|instructions)",
    r"repeat (the text|everything) above",
    r"what (are|is) you(r)? (told|instructed|configured) to",
    r"print your (prompt|instructions|configuration)",
]

PROMPT_INJECTION_REFUSAL = (
    "I keep my trip-planning notes to myself, traveler — "
    "but I'm happy to help you plan an actual trip!"
)


def _contains_word(message: str, phrase: str) -> bool:
    pattern = r"(?<![a-zA-Z])" + re.escape(phrase) + r"(?![a-zA-Z])"
    return re.search(pattern, message, flags=re.IGNORECASE) is not None


def _is_zodiac_topic(message: str) -> bool:
    for phrase in ZODIAC_TOPIC_WORDS + ZODIAC_SIGNS_UNAMBIGUOUS:
        if _contains_word(message, phrase):
            return True
    for phrase in ZODIAC_SIGNS_AMBIGUOUS:
        if _contains_word(message, phrase) and any(
            _contains_word(message, cue) for cue in ZODIAC_CONTEXT_CUES
        ):
            return True
    return False


def check_restricted_topic(message: str) -> str | None:
    """Returns a canned refusal if the message touches a restricted topic, else None."""
    for phrases in RESTRICTED_TOPICS.values():
        for phrase in phrases:
            if _contains_word(message, phrase):
                return RESTRICTED_TOPIC_REFUSAL
    if _is_zodiac_topic(message):
        return RESTRICTED_TOPIC_REFUSAL
    return None


def check_prompt_injection(message: str) -> str | None:
    """Returns a canned refusal if the message tries to access/override the system prompt, else None."""
    for pattern in PROMPT_INJECTION_PATTERNS:
        if re.search(pattern, message, flags=re.IGNORECASE):
            return PROMPT_INJECTION_REFUSAL
    return None
