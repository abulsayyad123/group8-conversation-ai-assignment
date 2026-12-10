"""Recognize desk commands, synthetic identifiers and pickup preferences."""
import re
import unicodedata
from dataclasses import dataclass


@dataclass
class Message:
    intent: str
    rx: str | None = None
    pickup: str | None = None
    rx_error: bool = False
    pickup_error: bool = False


COMMANDS = {
    "confirm": ("confirm", "yes", "yes please", "yes, please", "please confirm", "please submit", "submit", "go ahead", "confirm it"),
    "status": ("status", "my request", "my case", "show my request", "check status"),
    "new": ("new", "new request", "start over", "start again"),
    "discard": ("cancel", "cancel draft", "discard", "discard draft", "no", "no thanks"),
    "review_here": ("keep this pickup", "keep my pickup", "review here", "flag for review", "request review"),
    "help": ("help", "hello", "hi", "demo ids", "show examples"),
    "locations": ("locations", "pickup options", "where can i pick up", "list pickup locations"),
    "begin": ("refill", "refill please", "i need a refill", "request a refill", "i want a refill"),
}
# Capture the whole candidate so RX-10012 and RX-1001x cannot become RX-1001.
RX_TOKEN = re.compile(r"\brx[\s-]*(\w+(?:[._/-]\w+)*)\b")
SITES = {
    "Central": re.compile(r"\b(?:central|main (?:desk|branch|counter))\b"),
    "Riverside": re.compile(r"\b(?:riverside|river (?:desk|branch|counter))\b"),
}
PICKUP_CUE = re.compile(r"\b(?:at|pickup|pick up|branch|counter)\b")
CLINICAL = re.compile(r"\b(?:dose|dosage|side effects?|symptoms?|pain|pills?|tablets?|interactions?|medication advice)\b")
NEGATION = re.compile(r"\b(?:not|don'?t|do not|never|except|neither)\b")


def parse(raw: str, expected: str | None = None) -> Message:
    text = unicodedata.normalize("NFKC", raw).casefold().replace("’", "'")
    text = text.translate(str.maketrans({"‐": "-", "‑": "-", "–": "-"}))
    text = " ".join(text.strip().strip(".!? ").split())
    for intent, phrases in COMMANDS.items():
        if text in phrases:
            return Message(intent)
    if CLINICAL.search(text):
        return Message("clinical")
    sites = [name for name, pattern in SITES.items() if pattern.search(text)]
    tokens = RX_TOKEN.findall(text)
    has_prefix = bool(re.search(r"\brx", text))
    if not tokens and not has_prefix and expected == "rx" and re.fullmatch(r"\d{4}", text):
        tokens = [text]
    if NEGATION.search(text):
        if sites or PICKUP_CUE.search(text):
            return Message("fields", pickup_error=True)
        if tokens or has_prefix:
            return Message("fields", rx_error=True)
        return Message("clarify")
    result = Message("fields")
    if tokens or has_prefix:
        if len(tokens) == 1 and len(re.findall(r"\brx", text)) <= 1 and re.fullmatch(r"[0-9]{4}", tokens[0]):
            result.rx = "RX-" + tokens[0]
        else:
            result.rx_error = True
    if result.rx and re.search(r"\bor\s+[0-9]{4}\b", text):
        result.rx, result.rx_error = None, True
    if len(sites) == 1 and not re.search(r"\bor\b", text):
        result.pickup = sites[0]
    elif sites or PICKUP_CUE.search(text) or (not has_prefix and re.search(r"\b(?:use|change to|switch to|instead)\b", text)):
        result.pickup_error = True
    if not (result.rx or result.pickup or result.rx_error or result.pickup_error):
        if expected == "pickup":
            result.pickup_error = True
        elif expected == "rx" and re.fullmatch(r"[\d-]+", text):
            result.rx_error = True
        else:
            result.intent = "unknown"
    return result
