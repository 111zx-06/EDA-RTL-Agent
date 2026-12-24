"""Simulation risk hints only. Never reject or transform Gold on a lexical match."""
import re

from src.utils.schemas import RTLProfile
from src.utils.verilog_utils import IDENT_RE, scan_4state_sites

_IGNORE = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"', re.S)
_EVENT = re.compile(r"\balways\s*(?P<event>@\s*\((?P<signals>[^()]*)\))")
_DRIVER = re.compile(r"\b(?:assign\s+|(?:wire|tri)\s+(?:signed\s+)?(?:\[[^]]+\]\s*)?)(" + IDENT_RE + r")\s*=")


def _clean(text):
    return _IGNORE.sub(lambda m: " " * len(m[0]), text)


def comb_risks(profile: RTLProfile, gold: str, cand: str) -> tuple[str, ...]:
    if profile.is_sequential:
        return ()
    reasons = set()
    if profile.has_4state_literals or profile.has_casex_casez:
        reasons.add("gold_four_state")
    for text in (gold, cand):
        src = _clean(text)
        if scan_4state_sites(src) or re.search(r"'[xXzZ]\b", src):
            reasons.add("four_state")
        if re.search(r"\balways\s*@(?!\s*(?:\*|\(\s*\*\s*\)))", src):
            reasons.add("explicit_events")
        # Over-approximate reads for multiple blocks, functions and generated code.
        if re.search(r"\balways(?:_comb)?\b", src) and (
                _DRIVER.search(src) or re.search(r"\b(?:assign|function|generate)\b|`", src)
                or len(re.findall(r"\balways(?:_comb)?\b", src)) > 1):
            reasons.add("derived_reads")
    return tuple(sorted(reasons))


def try_comb_sensitivity_fix(text: str, profile: RTLProfile) -> str | None:
    if profile.is_sequential or profile.has_latches:
        return None
    src = _clean(text)
    if len(re.findall(r"\balways\w*\b", src)) != 1 or re.search(
            r"\b(?:posedge|negedge|initial|generate|function|task|wait)\b|<=|#\s*\d", src):
        return None
    m = _EVENT.search(src)
    if not m or not re.fullmatch(IDENT_RE + r"(?:\s*(?:,|\bor\b)\s*" + IDENT_RE + r")*",
                                 m["signals"].strip()):
        return None
    driven = set(_DRIVER.findall(src))
    missing = driven - set(re.findall(IDENT_RE, m["signals"]))
    body = re.split(r"\b(?:assign|endmodule|wire)\b", src[m.end():])[0]
    if not missing.intersection(re.findall(IDENT_RE, body)):
        return None
    return text[:m.start("event")] + "@(*)" + text[m.end("event"):]
