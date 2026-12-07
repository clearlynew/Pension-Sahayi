"""Keyword normalisation: give the keyword rules (llm.rule_classify) the same sentence in the forms they know.

People type Malayalam in English letters ("Manglish") and spell it many ways ("kittunnilla", "kitunila"); speech-to-text writes
English words in Malayalam script ("ക്രെഡിറ്റ്", "ഫിംഗർപ്രിന്റ്"); and Malayalam glues endings onto words ("ക്രെഡിറ്റായില്ല").
normalise() keeps the sentence as it was and ADDS:
  1. the Malayalam word for each known typed-Malayalam word, matched after folding the spelling (double letters, long vowels, th/t ...);
  2. the English word for each known English loanword written in Malayalam script, matched on its stem, so endings do not matter;
  3. "not <word>" / "not <word>ed" for the "<word> aayilla / ആയില്ല / cheythilla" shape ("credit aayilla" = not credited),
     and "<word>ed?" for its question form ("credit aayo" = credited?);
  4. the word with a common Malayalam ending removed (-ഉം, -ിൽ, -ിലെ, -ിന്റെ, -ാണ് ...).
Nothing is taken away, so every rule that matched before still matches. Only the keyword fallback uses this; the language model gets the
person's own words. The word lists were written from general knowledge (see tests/tuning_corpus.py) and need a native speaker's review."""
from __future__ import annotations

import re
import unicodedata

ENABLED = True

# ---- 1. typed Malayalam -> Malayalam script --------------------------------------------------------------------------------
# each line: Malayalam | typed spellings. Spellings are folded (see fold()), so one or two per word are enough.
_MG = """
കിട്ടുന്നില്ല | kittunnilla kittunilla kitunnilla kittanilla
കിട്ടിയില്ല | kittiyilla kittiyila kittilla kittiyittilla kittiyitilla
കിട്ടാതായി | kittathayi kittaathaayi kittaathayi
കിട്ടിയോ | kittiyo kittiyoo
വന്നില്ല | vannilla vannila vanilla
വന്നിട്ടില്ല | vannittilla vannitilla vanittilla
വരുന്നില്ല | varunnilla varunila
വന്നോ | vanno vannoo vanno
നിന്നു | ninnu nintu ninnupoyi ninnu_poyi
നിലച്ചു | nilachu nilachupoyi nilachu_poyi
മുടങ്ങി | mudangi mudangiyittu mudangipoyi mudangiyirikkunnu
നിർത്തി | nirthi nirthiyu nirthalakki
ലഭിച്ചില്ല | labhichilla labichilla labhikkunnilla
ഇല്ല | illa ila
മസ്റ്ററിംഗ് | mastaring masttering musttering mastering mustering masteringinu mastaringinu musteringinu
വിരലടയാളം | viraladayalam viral_adayalam
ജീവൻ രേഖ | jeevanrekha jeevan_rekha
വീട്ടിൽ | veettil veetil vittil veettilekku
എത്തിക്കുന്നില്ല | ethikkunnilla ethikunnilla ethunnilla
കൊണ്ടുതരുന്നില്ല | kondutharunnilla kondu_tharunnilla tharunnilla
ബാങ്കിൽ പോ | bankil_pokanam bankil_poganam bankil_pokan
വരുമാന | varumana varumanam
സർട്ടിഫിക്കറ്റ് | sarttifikket sertificate sarttifikkattu sartifikket
രേഖ | rekha rekhakal rekhakalum
സമർപ്പിക്കണം | samarppikkanam samarpikkanam
അവസാന തീയതി | avasana_theeyathi avasaana_thiyathi
പരാതി | parathi paraathi paradhi parathiyum
മറുപടി ഇല്ല | marupadi_illa marupadi_tharunnilla marupadiyilla
ശ്രദ്ധിക്കുന്നില്ല | shraddhikkunnilla sradhikkunnilla sraddhikkunnilla shradhikkunnilla
മോശമായി | moshamayi moshamaayi mosamayi
പെരുമാറി | perumari perumaari
തള്ളി | thalli thalliyu
പെൻഷൻ | pension penshan pention pensionu
സസ്പെൻഡ് | sasped saspend suspend
ലിസ്റ്റിൽ | listil listilu
പേര് | peru
ഉണ്ടോ | undo undoo
"""

# ---- 2. English loanwords in Malayalam script -> English ---------------------------------------------------------------------
_LOAN = """
ക്രെഡിറ്റ് credit | ഡെപ്പോസിറ്റ് deposit | ഡെപോസിറ്റ് deposit | അക്കൗണ്ട് account | ട്രാൻസ്ഫർ transfer | പേയ്മെന്റ് payment |
സസ്പെൻഡ് suspended | സസ്പെന്റ് suspended | ഫിംഗർപ്രിന്റ് fingerprint | ഫിംഗർ പ്രിന്റ് fingerprint | ബയോമെട്രിക് biometric |
വെരിഫിക്കേഷൻ verification | ലൈഫ് സർട്ടിഫിക്കറ്റ് life certificate | മസ്റ്ററിങ് mustering | സർട്ടിഫിക്കറ്റ് certificate |
ഡോക്യുമെന്റ് document | സബ്മിറ്റ് submit | ഡെഡ്ലൈൻ deadline | ഡെഡ്‌ലൈൻ deadline | ലാസ്റ്റ് ഡേറ്റ് deadline | ഇൻകം income |
ഹോം ഡെലിവറി home delivery | ഡോർ സ്റ്റെപ്പ് door step | ഡെലിവറി delivery | കംപ്ലൈന്റ് complaint | കംപ്ലയിന്റ് complaint |
റിജക്ട് rejected | റിജെക്ട് rejected | ഓഫീസർ officer | ക്ലർക്ക് clerk | റൂഡ് rude | സ്റ്റാഫ് staff | സ്റ്റാറ്റസ് status | ലിസ്റ്റ് list
"""

# ---- 3. "<word> has not happened" ------------------------------------------------------------------------------------------------
_NEG_AUX_LATIN = {"aayilla", "ayilla", "aayittilla", "ayittilla", "aayitilla", "cheythilla", "cheythittilla", "cheythitilla", "aakunnilla", "avunnilla"}
_Q_AUX_LATIN = {"aayo", "ayo", "aayoo", "aayitundo", "aayittundo"}
_NEG_AUX_ML = ("ആയില്ല", "ആയിട്ടില്ല", "ചെയ്തില്ല", "ചെയ്തിട്ടില്ല", "ആകുന്നില്ല")
_Q_AUX_ML = ("ആയോ", "ആയിട്ടുണ്ടോ")
_FUSED_NEG = ("ായില്ല", "ായിട്ടില്ല")              # ക്രെഡിറ്റായില്ല = ക്രെഡിറ്റ് + ആയില്ല
_FUSED_Q = ("ായോ", "ായിട്ടുണ്ടോ")

# ---- 4. common Malayalam endings ---------------------------------------------------------------------------------------------------
_ENDINGS = ("ിന്റെ", "ന്റെ", "ിലേക്ക്", "ിലെ", "ിൽ", "ിന്", "ിനു", "ും", "ഉം", "ാണ്", "ആണ്", "ുടെ", "യുടെ", "ോട്")


def fold(word: str) -> str:
    """One key for the many ways a Malayalam word is typed in English letters."""
    w = word.lower().replace("w", "v").replace("zh", "l").replace("th", "t").replace("dh", "d").replace("sh", "s").replace("ph", "f")
    w = re.sub(r"(.)\1+", r"\1", w)                 # kittunnilla -> kitunila, veettil -> vetil, aa -> a
    return w


def _lines(src: str) -> list[str]:
    return [x.strip() for x in src.strip().splitlines() if x.strip()]


_MG_MAP: dict[str, str] = {}
for _line in _lines(_MG):
    _ml, _spellings = (s.strip() for s in _line.split("|"))
    for _s in _spellings.split():
        _MG_MAP[fold(_s.replace("_", ""))] = _ml
_LOAN_MAP = sorted((re.fullmatch("([\u0d00-\u0d7f\u200c\u200d ]+?) +([a-z ]+)", p.strip()).groups() for p in _LOAN.replace("\n", " ").split("|") if p.strip()),
                   key=lambda kv: -len(kv[0]))         # longest first: "ലൈഫ് സർട്ടിഫിക്കറ്റ്" before "സർട്ടിഫിക്കറ്റ്"


def _stem_ml(tok: str) -> str:
    """The Malayalam stem a loanword lookup can match: the virama of the dictionary form is dropped, so -ിൽ / -ായില്ല endings still match."""
    return tok[:-1] if tok.endswith("്") else tok


def _en(tok: str) -> str | None:
    """The English word for a token: itself if it is in English letters, else a known loanword it starts with."""
    if re.fullmatch(r"[a-z]+", tok):
        return tok
    for ml, en in _LOAN_MAP:
        if " " not in ml and tok.startswith(_stem_ml(ml)):
            return en
    return None


_IRREG = {"pay": "paid", "send": "sent", "get": "got", "give": "given", "transfer": "transferred", "submit": "submitted", "suspend": "suspended"}


def _past(w: str) -> str:
    if w in _IRREG or w.endswith("ed"):
        return _IRREG.get(w, w)
    return w + ("d" if w.endswith("e") else "ed")


def normalise(text: str) -> str:
    """The sentence followed by what additions() found ("... | ..."), for reading and debugging."""
    extra = additions(text)
    return text + " | " + extra if extra else text


def additions(text: str) -> str:
    """The sentence's known words in the forms the keyword rules know, in the order they were said; "" when there are none."""
    if not ENABLED or not text:
        return ""
    t = unicodedata.normalize("NFC", text.lower()).replace("\u200d", "").replace("\u200c", "")
    add: list[str] = []
    for ml, en in _LOAN_MAP:                            # loanwords of two words first ("ലൈഫ് സർട്ടിഫിക്കറ്റ്" is not just "certificate")
        if " " in ml and ml in t:
            add.append(en)
            t = t.replace(ml, " ")
    toks = re.findall("[a-z]+|[ഀ-ൿ]+", t)
    for i, tok in enumerate(toks):
        prev = toks[i - 1] if i else ""
        nxt = toks[i + 1] if i + 1 < len(toks) else ""
        if re.fullmatch(r"[a-z]+", tok):
            if fold(tok) == "ninu" and (prev == "il" or prev.endswith("il")):
                continue                                # "officil ninnu" = from the office, not "it stopped"
            ml = _MG_MAP.get(fold(tok)) or (_MG_MAP.get(fold(tok + nxt)) if nxt and re.fullmatch(r"[a-z]+", nxt) else None)
            if ml:
                add.append(ml)
            if tok in _NEG_AUX_LATIN and prev and (w := _en(prev)):
                add += [f"not {w}", f"not {_past(w)}"]
            if tok in _Q_AUX_LATIN and prev and (w := _en(prev)):
                add.append(f"{_past(w)}?")
            continue
        for ending in _FUSED_NEG + _FUSED_Q:          # ക്രെഡിറ്റായില്ല: the loanword with "has not happened" glued on
            if tok.endswith(ending) and (w := _en(tok[: -len(ending)] + "്")):
                add.append(f"not {_past(w)}" if ending in _FUSED_NEG else f"{_past(w)}?")
        if tok in _NEG_AUX_ML and prev and (w := _en(prev)):
            add += [f"not {w}", f"not {_past(w)}"]
        if tok in _Q_AUX_ML and prev and (w := _en(prev)):
            add.append(f"{_past(w)}?")
        if (w := _en(tok)) and not re.fullmatch(r"[a-z]+", tok):
            add.append(w)
        for ending in _ENDINGS:
            if tok.endswith(ending) and len(tok) > len(ending) + 2:
                add.append(tok[: -len(ending)])
                break
    return " ".join(dict.fromkeys(add))
