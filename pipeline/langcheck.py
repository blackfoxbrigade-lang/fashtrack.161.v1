"""Headline language check (regression scenario 40). Each feed's language comes from its configuration; this checks
it against the headlines themselves. Non-Latin scripts are recognised by their letters; Latin-script languages by
common function words. A feed whose headlines are clearly in another language is routed by the detected language
(so its stories reach the right classifier instead of being silently missed) and reported on the Data page.
"""
import re

SCRIPTS = [("fa", re.compile(r"[\u067E\u0686\u0698\u06AF\u06A9\u06CC]")), ("ar", re.compile(r"[\u0600-\u06FF]")), ("ru", re.compile(r"[\u0400-\u04FF]")),
           ("zh", re.compile(r"[\u4E00-\u9FFF]")), ("ja", re.compile(r"[\u3040-\u30FF]")), ("ko", re.compile(r"[\uAC00-\uD7AF]")),
           ("el", re.compile(r"[\u0370-\u03FF]")), ("he", re.compile(r"[\u0590-\u05FF]")), ("hi", re.compile(r"[\u0900-\u097F]"))]
STOP = {
    "en": "the of and to in is for on with as by at from after over says new are was will his her their be has have not who amid",
    "fr": "le la les des du de et un une en pour sur au aux est dans par avec qui sont pas plus son ses ont après contre selon",
    "es": "el la los las de del y en un una por para con que se al es su sus tras sobre más entre como ante según contra",
    "pt": "o a os as de do da dos das e em um uma por para com que no na ao nos nas mais sobre após contra pelo pela",
    "de": "der die das und in den von mit für auf ist im dem nicht ein eine zu bei nach des sich wird gegen über vor",
    "tr": "ve bir bu ile için da de olarak sonra gibi daha çok ne mi en ilk yeni karşı",
    "pl": "się oraz przez dla który która po przy nad jak jest już ze przeciw podczas jako przed między rząd są nie będzie",
    "it": "il lo la gli le di del della dei e un una per con che non sono nel nella al alla dopo contro",
}
STOP = {k: set(v.split()) for k, v in STOP.items()}
WORD = re.compile(r"[^\W\d_]+", re.U)
# same family: a Spanish feed with some Portuguese words is not misconfigured, so only a clear winner counts
MIN_TITLES, MIN_SHARE = 8, 0.7


def guess(text):
    """Language code of one headline, or None when it cannot be told."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return None
    for code, rx in SCRIPTS:
        n = len(rx.findall(text))
        if n and n / len(letters) >= (0.02 if code == "fa" else 0.3):
            if code == "fa" and not SCRIPTS[1][1].search(text):
                continue
            if code == "ru":
                # Shared Cyrillic characters alone do not identify a language.
                uk = bool(re.search("[їєґі]", text.lower()))
                ru = bool(re.search("[ыэъё]", text.lower()))
                if uk == ru:
                    return None
                return "uk" if uk else "ru"
            return code
    words = [w.lower() for w in WORD.findall(text)]
    hits = sorted(((sum(w in s for w in words), k) for k, s in STOP.items()), reverse=True)
    (best, code), (second, _) = hits[0], hits[1]
    return code if best >= 2 and best > second else None


def feed_language(titles, configured):
    """None if the headlines agree with the configured language (or cannot be told); otherwise
    {"configured", "detected", "share", "titles"}: the language most headlines are in, when it is clear."""
    votes = [g for g in (guess(t) for t in titles) if g]
    if len(votes) < MIN_TITLES:
        return None
    # A few distinctive words in an otherwise ambiguous Cyrillic feed should
    # not overwrite its configured language.
    if configured in {"ru", "uk"} and len(votes) < len(titles) / 2:
        return None
    top = max(set(votes), key=votes.count)
    share = votes.count(top) / len(votes)
    if top == (configured or "en") or share < MIN_SHARE or votes.count(configured or "en") / len(votes) > 0.2:
        return None
    return {"configured": configured or "en", "detected": top, "share": round(share, 2), "titles": len(votes)}
