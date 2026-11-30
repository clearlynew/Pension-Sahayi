"""Kerala's local bodies (grama panchayats, municipalities, corporations): matching what a person says or types to the real name.

Why: the letter goes to "the Secretary of <their local body>", so the name must be the official one. People say "kodungalloor",
"Kodungallur nagarasabha", or the Malayalam name; speech recognition adds its own spelling. Everything here is offline.

Data: backend/data/kerala_local_bodies.json - 941 grama panchayats and 87 municipalities from Wikidata (CC0), plus the 6 corporations
(see backend/data/README.md). Each entry: en / ml (name without the type word), type, full_en / full_ml, district.
"""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from rapidfuzz import fuzz

DATA = Path(__file__).resolve().parent / "data" / "kerala_local_bodies.json"
_ML = re.compile(r"[ഀ-ൿ]")
_TYPE_WORDS_EN = re.compile(r"\b(grama|gram|grāma|panchayat|panchayath|municipality|municipal|corporation|council|nagarasabha|nagar sabha|muncipality)\b", re.I)
_TYPE_WORDS_ML = re.compile(r"(ഗ്രാമ\s*പഞ്ചായത്ത്|പഞ്ചായത്ത്|നഗരസഭ|കോർപ്പറേഷൻ|മുനിസിപ്പാലിറ്റി)")
_CHILLU = {"ര": "ർ", "ല": "ൽ", "ള": "ൾ", "ണ": "ൺ", "ന": "ൻ"}
_TYPE_HINT = {"municipality": "municipality", "municipal": "municipality", "nagarasabha": "municipality", "nagar sabha": "municipality",
              "corporation": "corporation", "panchayat": "grama_panchayat", "panchayath": "grama_panchayat", "grama": "grama_panchayat", "gram": "grama_panchayat"}


# Old / English names people still use.
ALIASES = {"trivandrum": "thiruvananthapuram", "cochin": "kochi", "calicut": "kozhikode", "quilon": "kollam", "cannanore": "kannur",
           "trichur": "thrissur", "alleppey": "alappuzha", "palghat": "palakkad", "badagara": "vadakara", "tellicherry": "thalassery",
           "cranganore": "kodungallur", "kottayam town": "kottayam", "tvm": "thiruvananthapuram"}


def _key_en(s: str) -> str:
    """Spelling-insensitive key for English/Manglish: 'Kozhikkode', 'Kozhikode', 'Calicut'-style variants land close together."""
    s = re.sub(r"[^a-z]", "", s.lower().replace("-", " "))
    for a, b in (("zh", "l"), ("th", "t"), ("dh", "d"), ("kh", "k"), ("gh", "g"), ("bh", "b"), ("ph", "p"), ("sh", "s"), ("oo", "u"), ("ee", "i"),
                 ("aa", "a"), ("ou", "u"), ("w", "v"), ("y", "i")):
        s = s.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", s)


def _key_ml(s: str) -> str:
    s = unicodedata.normalize("NFC", s)
    s = re.sub("([രലളണന])്‍", lambda m: _CHILLU[m[1]], s)
    s = re.sub("([രലളണന])്(?=\\s|$)", lambda m: _CHILLU[m[1]], s)
    s = _TYPE_WORDS_ML.sub(" ", s.replace("‍", ""))
    return re.sub(r"\s+", "", s)


@lru_cache(maxsize=1)
def bodies() -> list[dict]:
    rows = json.loads(DATA.read_text(encoding="utf8"))
    names = {}
    for r in rows:
        names.setdefault(r["en"].lower(), []).append(r)
    for r in rows:
        r["k_en"], r["k_ml"] = _key_en(r["en"]), _key_ml(r["ml"])
        r["dup"] = len(names[r["en"].lower()]) > 1          # the same name exists in more than one district: the district is shown
    return rows


@lru_cache(maxsize=1)
def _district_keys() -> frozenset:
    return frozenset(_key_en(b["district"]) for b in bodies() if b.get("district"))


def label(b: dict, lang: str = "en") -> str:
    base = b["full_ml"] if lang == "ml" else b["full_en"]
    return f"{base}, {b['district']}" if b.get("district") and b["dup"] else base


def _split_query(q: str) -> tuple[str, str | None, str]:
    """-> (name part, type hint, district hint): 'Pallickal Grama Panchayat, Kollam' -> ('Pallickal', 'grama_panchayat', 'Kollam')."""
    parts = re.split(r"\s*[,(]\s*", q.strip(), maxsplit=1)
    q, district = parts[0], (parts[1].strip(" )") if len(parts) > 1 else "")
    hint = None
    for w in _TYPE_WORDS_EN.findall(q):
        hint = hint or _TYPE_HINT.get(w.lower())
    if re.search(r"നഗരസഭ|മുനിസിപ്പാലിറ്റി", q):
        hint = "municipality"
    elif "കോർപ്പറേഷൻ" in q:
        hint = "corporation"
    elif re.search(r"പഞ്ചായത്ത്", q):
        hint = "grama_panchayat"
    name = re.sub(r"\s+", " ", _TYPE_WORDS_ML.sub(" ", _TYPE_WORDS_EN.sub(" ", q))).strip()
    if not district and " " in name and not _ML.search(name):                  # "alakode kannur": a district named at the end
        head, _, tail = name.rpartition(" ")
        if _key_en(tail) in _district_keys():
            name, district = head, tail
    return name, hint, district


def search(query: str, limit: int = 5) -> list[dict]:
    """Best matches first: [{"body": entry, "score": 0-100}]. Score 100 = same name apart from spelling."""
    name, hint, district = _split_query(query or "")
    if len(name) < 2:
        return []
    ml = bool(_ML.search(name))
    if not ml:
        name = ALIASES.get(name.lower().strip(), name)
    key = _key_ml(name) if ml else _key_en(name)
    if len(key) < 2:
        return []
    out = []
    for b in bodies():
        ref = b["k_ml"] if ml else b["k_en"]
        s = fuzz.ratio(key, ref)
        if len(key) >= 4 and (ref.startswith(key) or key.startswith(ref)) and s < 92:
            s = max(s, 78 + 12 * min(len(key), len(ref)) / max(len(key), len(ref)))      # "Kodung" -> Kodungallur
        if hint and b["type"] == hint:
            s += 3
        if district and b.get("district") and _key_en(district) in _key_en(b["district"]):
            s += 8
        out.append({"body": b, "score": round(s, 1)})                   # not capped yet: a district hint must be able to break a tie at 100
    out.sort(key=lambda x: (-x["score"], {"corporation": 0, "municipality": 1, "grama_panchayat": 2}[x["body"]["type"]], x["body"]["en"]))
    for r in out[:limit]:
        r["raw"], r["score"] = r["score"], min(100.0, r["score"])
    return out[:limit]


def resolve(query: str) -> dict | None:
    """The one best match when the name is clear, else None. {"body", "score", "alternatives": [...]}.
    A near-tie between different bodies (same name in two districts) is NOT clear unless the district was given."""
    res = search(query, 6)
    if not res or res[0]["score"] < 86:               # below this a near-miss ("ernakulam" -> "Arakulam") would be a wrong guess
        return None
    top = res[0]
    close = [r for r in res[1:] if r["raw"] >= top["raw"] - 4]
    return {"body": top["body"], "score": top["score"], "alternatives": [r["body"] for r in close]}


def value(query: str) -> dict | None:
    """The profile value for a local body: {"v": full English name, "ml": full Malayalam name, "en": full English name, ...}."""
    r = resolve(query)
    if not r:
        return None
    b = r["body"]
    # a name used in two districts carries its district, so the letter is addressed to the right office
    return {"v": label(b, "en"), "ml": label(b, "ml"), "en": label(b, "en"), "district": b.get("district", ""),
            "kind": b["type"], "ambiguous": bool(r["alternatives"])}


# The fourteen districts, in the usual order: (English, Malayalam).
DISTRICTS = [("Thiruvananthapuram", "തിരുവനന്തപുരം"), ("Kollam", "കൊല്ലം"), ("Pathanamthitta", "പത്തനംതിട്ട"), ("Alappuzha", "ആലപ്പുഴ"),
             ("Kottayam", "കോട്ടയം"), ("Idukki", "ഇടുക്കി"), ("Ernakulam", "എറണാകുളം"), ("Thrissur", "തൃശ്ശൂർ"), ("Palakkad", "പാലക്കാട്"),
             ("Malappuram", "മലപ്പുറം"), ("Kozhikode", "കോഴിക്കോട്"), ("Wayanad", "വയനാട്"), ("Kannur", "കണ്ണൂർ"), ("Kasaragod", "കാസർഗോഡ്")]


def district_of(local_body: str) -> dict | None:
    """{'en','ml'} of the district a local body is in, or None."""
    r = resolve(local_body or "") if local_body else None
    d = ((r or {}).get("body") or {}).get("district")
    return {"en": d, "ml": dict(DISTRICTS).get(d, d)} if d else None


_JILLA = re.compile(r"ജില്ല|\b(?:district|jilla|jillayil|zilla)\b|jilla", re.I)
_ML_STEMS = {"തിരുവനന്തപുരം": ("തിരുവനന്തപുര",), "കൊല്ലം": ("കൊല്ല",), "പത്തനംതിട്ട": ("പത്തനംതിട്ട",), "ആലപ്പുഴ": ("ആലപ്പുഴ",), "കോട്ടയം": ("കോട്ടയ",),
             "ഇടുക്കി": ("ഇടുക്കി",), "എറണാകുളം": ("എറണാകുള",), "തൃശ്ശൂർ": ("തൃശ്ശൂ", "തൃശൂ", "തൃശ്ശൂര്"), "പാലക്കാട്": ("പാലക്കാട",),
             "മലപ്പുറം": ("മലപ്പുറ",), "കോഴിക്കോട്": ("കോഴിക്കോട",), "വയനാട്": ("വയനാട",), "കണ്ണൂർ": ("കണ്ണൂ",), "കാസർഗോഡ്": ("കാസർഗോഡ", "കാസർകോട")}


def district_in(text: str) -> str | None:
    """The English name of a district the person names ("I live in Thrissur district", "തൃശ്ശൂർ ജില്ല"), else None.
    Only when they say it is a district, or when no local body of that name is found (the district of Thiruvananthapuram and its
    corporation share a name, so a bare name stays the corporation)."""
    t = (text or "").strip()
    if not t:
        return None
    found = None
    for en, ml in DISTRICTS:
        stems = _ML_STEMS.get(ml, (ml,))
        if any(s in t for s in stems):
            found = en
            break
    if not found:
        words = [_key_en(w) for w in re.findall(r"[A-Za-z]+", t)]
        for en, _ in DISTRICTS:
            k = _key_en(en)
            alias = [_key_en(a) for a, v in ALIASES.items() if v == en.lower()]
            if k in words or any(a in words for a in alias):
                found = en
                break
    if not found or _TYPE_WORDS_EN.search(t) or re.search(r"നഗരസഭ|മുനിസിപ്പാലിറ്റി|കോർപ്പറേഷൻ|പഞ്ചായത്ത്", t):
        return None
    if _JILLA.search(t):
        return found
    return found if not resolve(t) else None
