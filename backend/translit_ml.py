"""English words and names -> Malayalam script, so the offline Malayalam voice can pronounce them.

The offline voice cannot read Latin letters. Known words and common Kerala names come from a dictionary; anything else
goes through a rough rule-based converter (pronounceable, not always exact). The Sarvam voice does not need this.
Spellings in DICT were written from general knowledge and should be reviewed by a native speaker."""
from __future__ import annotations

import re

from indic_transliteration import sanscript

from .textutil import LETTER_NAMES, ml_number

_PLACES = """thiruvananthapuram തിരുവനന്തപുരം|trivandrum തിരുവനന്തപുരം|kollam കൊല്ലം|pathanamthitta പത്തനംതിട്ട|alappuzha ആലപ്പുഴ|alleppey ആലപ്പുഴ|
kottayam കോട്ടയം|idukki ഇടുക്കി|ernakulam എറണാകുളം|kochi കൊച്ചി|cochin കൊച്ചി|thrissur തൃശ്ശൂർ|trichur തൃശ്ശൂർ|palakkad പാലക്കാട്|
malappuram മലപ്പുറം|kozhikode കോഴിക്കോട്|calicut കോഴിക്കോട്|wayanad വയനാട്|kannur കണ്ണൂർ|kasaragod കാസർഗോഡ്|kodungallur കൊടുങ്ങല്ലൂർ|
chalakudy ചാലക്കുടി|guruvayur ഗുരുവായൂർ|irinjalakuda ഇരിങ്ങാലക്കുട|kunnamkulam കുന്നംകുളം|thalassery തലശ്ശേരി|payyannur പയ്യന്നൂർ|
vadakara വടകര|perinthalmanna പെരിന്തൽമണ്ണ|tirur തിരൂർ|ponnani പൊന്നാനി|attingal ആറ്റിങ്ങൽ|neyyattinkara നെയ്യാറ്റിൻകര|varkala വർക്കല|
kayamkulam കായംകുളം|chengannur ചെങ്ങന്നൂർ|thiruvalla തിരുവല്ല|pala പാലാ|changanassery ചങ്ങനാശ്ശേരി|muvattupuzha മൂവാറ്റുപുഴ|aluva ആലുവ|
angamaly അങ്കമാലി|perumbavoor പെരുമ്പാവൂർ|kothamangalam കോതമംഗലം|munnar മൂന്നാർ|thodupuzha തൊടുപുഴ|kattappana കട്ടപ്പന|vypin വൈപ്പിൻ|
kerala കേരളം|india ഇന്ത്യ|mattancherry മട്ടാഞ്ചേരി|fortkochi ഫോർട്ട് കൊച്ചി|edappally ഇടപ്പള്ളി|kakkanad കാക്കനാട്|vaikom വൈക്കം"""

_WORDS = """of ഓഫ്|the ദ|and ആൻഡ്|is ഈസ്|to ടു|for ഫോർ|in ഇൻ|pension പെൻഷൻ|pensioner പെൻഷൻകാരൻ|aadhaar ആധാർ|aadhar ആധാർ|passbook പാസ്ബുക്ക്|otp ഒ ടി പി|whatsapp വാട്സ്ആപ്പ്|sms എസ് എം എസ്|akshaya അക്ഷയ|
panchayat പഞ്ചായത്ത്|municipality നഗരസഭ|corporation കോർപ്പറേഷൻ|mustering മസ്റ്ററിംഗ്|thirachil തിരച്ചിൽ|welfare ക്ഷേമ|office ഓഫീസ്|board ബോർഡ്|
certificate സർട്ടിഫിക്കറ്റ്|income ഇൻകം|document ഡോക്യുമെന്റ്|status സ്റ്റാറ്റസ്|online ഓൺലൈൻ|bank ബാങ്ക്|branch ബ്രാഞ്ച്|mobile മൊബൈൽ|phone ഫോൺ|app ആപ്പ്|
ok ഓകെ|okay ഓകെ|yes യെസ്|no നോ|demo ഡെമോ|simulated സിമുലേറ്റഡ്|letter ലെറ്റർ|appeal അപ്പീൽ|complaint പരാതി|family ഫാമിലി|caregiver കെയർഗിവർ|
secretary സെക്രട്ടറി|district ജില്ല|fisheries ഫിഷറീസ്|fisherman മത്സ്യത്തൊഴിലാളി|widow വിധവ|disability ഭിന്നശേഷി|old വയോജന|age വയസ്സ്|
ksmart കെ സ്മാർട്ട്|k-smart കെ സ്മാർട്ട്|ksmart-2026 കെ സ്മാർട്ട്|gov ഗവ|lsgkerala എൽ എസ് ജി കേരള|www ഡബ്ല്യു ഡബ്ല്യു ഡബ്ല്യു|dot ഡോട്ട്|com കോം|in ഇൻ|
pension-sahayi പെൻഷൻ സഹായി|sahayi സഹായി|pension-sahayi പെൻഷൻ സഹായി"""

_NAMES_F = """mary മേരി|annamma അന്നമ്മ|saramma സാറാമ്മ|aleyamma ഏലിയാമ്മ|kunjamma കുഞ്ഞമ്മ|thresia ത്രേസ്യ|treesa ത്രേസ്യ|rosamma റോസമ്മ|elsy എൽസി|
leelamma ലീലാമ്മ|mariamma മറിയാമ്മ|susan സൂസൻ|lissy ലിസി|molly മോളി|daisy ഡെയ്സി|jessy ജെസ്സി|shiny ഷൈനി|sheela ഷീല|grace ഗ്രേസ്|kochuthresia കൊച്ചുത്രേസ്യ|
kunjumol കുഞ്ഞുമോൾ|lakshmi ലക്ഷ്മി|lakshmikutty ലക്ഷ്മിക്കുട്ടി|parvathy പാർവതി|janaki ജാനകി|kamalakshi കമലാക്ഷി|kalyani കല്യാണി|bhargavi ഭാർഗവി|
saraswathi സരസ്വതി|sarojini സരോജിനി|sulochana സുലോചന|thankamma തങ്കമ്മ|karthyayani കാർത്യായനി|meenakshi മീനാക്ഷി|radha രാധ|rajamma രാജമ്മ|
sarada ശാരദ|santha ശാന്ത|sushila സുശീല|vasanthi വസന്തി|vijayamma വിജയമ്മ|bhanumathi ഭാനുമതി|chinnamma ചിന്നമ്മ|devaki ദേവകി|gouri ഗൗരി|indira ഇന്ദിര|
kunjulakshmi കുഞ്ഞുലക്ഷ്മി|madhavi മാധവി|padmini പത്മിനി|subhadra സുഭദ്ര|leela ലീല|omana ഓമന|ammini അമ്മിണി|kunhamma കുഞ്ഞമ്മ|devi ദേവി|
fathima ഫാത്തിമ|aisha ആയിഷ|ayisha ആയിഷ|khadeeja ഖദീജ|kadeeja ഖദീജ|zainaba സൈനബ|zainab സൈനബ|nafeesa നഫീസ|rabia റാബിയ|rahmath റഹ്മത്ത്|
mariyumma മറിയുമ്മ|pathumma പാത്തുമ്മ|kunhayisha കുഞ്ഞായിഷ|haseena ഹസീന|shahida ഷാഹിദ|beevi ബീവി|umma ഉമ്മ"""

_NAMES_M = """thomas തോമസ്|joseph ജോസഫ്|varghese വർഗീസ്|mathew മാത്യു|mathai മത്തായി|chacko ചാക്കോ|kuriakose കുര്യാക്കോസ്|george ജോർജ്|abraham എബ്രഹാം|
philip ഫിലിപ്പ്|jacob ജേക്കബ്|paulose പൗലോസ്|antony ആന്റണി|augustine ഓഗസ്റ്റിൻ|francis ഫ്രാൻസിസ്|xavier സേവ്യർ|johny ജോണി|john ജോൺ|joy ജോയ്|
jose ജോസ്|babu ബാബു|biju ബിജു|shaji ഷാജി|saji സാജി|sebastian സെബാസ്റ്റ്യൻ|lonappan ലോനപ്പൻ|ouseph ഔസേപ്പ്|devassy ദേവസ്സി|ittoop ഇട്ടൂപ്പ്|
kunjumon കുഞ്ഞുമോൻ|raman രാമൻ|krishnan കൃഷ്ണൻ|gopalan ഗോപാലൻ|narayanan നാരായണൻ|sreedharan ശ്രീധരൻ|sridharan ശ്രീധരൻ|sivan ശിവൻ|velayudhan വേലായുധൻ|
balakrishnan ബാലകൃഷ്ണൻ|chandran ചന്ദ്രൻ|vasudevan വാസുദേവൻ|raghavan രാഘവൻ|madhavan മാധവൻ|kunjikrishnan കുഞ്ഞികൃഷ്ണൻ|damodaran ദാമോദരൻ|
divakaran ദിവാകരൻ|gangadharan ഗംഗാധരൻ|hariharan ഹരിഹരൻ|kumaran കുമാരൻ|mohanan മോഹനൻ|padmanabhan പത്മനാഭൻ|ramachandran രാമചന്ദ്രൻ|sasi ശശി|
sukumaran സുകുമാരൻ|surendran സുരേന്ദ്രൻ|suresh സുരേഷ്|vijayan വിജയൻ|unnikrishnan ഉണ്ണികൃഷ്ണൻ|rajan രാജൻ|ravi രവി|prasad പ്രസാദ്|prasobh പ്രശോഭ്|
anil അനിൽ|sunil സുനിൽ|kumar കുമാർ|kuttan കുട്ടൻ|appu അപ്പു|achutan അച്യുതൻ|ayyappan അയ്യപ്പൻ|ananthan അനന്തൻ|bhaskaran ഭാസ്കരൻ|janardhanan ജനാർദ്ദനൻ|
karunakaran കരുണാകരൻ|kesavan കേശവൻ|mukundan മുകുന്ദൻ|mohammed മുഹമ്മദ്|muhammad മുഹമ്മദ്|abdul അബ്ദുൾ|abdulla അബ്ദുള്ള|abubacker അബൂബക്കർ|
aboobacker അബൂബക്കർ|ibrahim ഇബ്രാഹിം|ismail ഇസ്മായിൽ|ali അലി|hassan ഹസ്സൻ|hussain ഹുസൈൻ|hamsa ഹംസ|kunhimon കുഞ്ഞിമോൻ|kunhahammed കുഞ്ഞഹമ്മദ്|
moidu മൊയ്തു|moideen മൊയ്തീൻ|pokker പോക്കർ|saidalavi സൈദലവി|salim സലീം|usman ഉസ്മാൻ|yusuf യൂസഫ്|ummer ഉമ്മർ|sulaiman സുലൈമാൻ|rahman റഹ്മാൻ|
rasheed റഷീദ്|majeed മജീദ്|basheer ബഷീർ|hima ഹിമ"""

_SURNAMES = """nair നായർ|menon മേനോൻ|pillai പിള്ള|kurup കുറുപ്പ്|warrier വാര്യർ|nambiar നമ്പ്യാർ|namboothiri നമ്പൂതിരി|panicker പണിക്കർ|kaimal കൈമൾ|
unnithan ഉണ്ണിത്താൻ|thampi തമ്പി|achary ആചാരി|asari ആശാരി|mooss മൂസ്|marar മാരാർ|pisharody പിഷാരടി|kartha കർത്ത|iyer അയ്യർ|kutty കുട്ടി|
nambeesan നമ്പീശൻ|mannadiar മന്നാടിയാർ|chettiar ചെട്ടിയാർ|poduval പൊതുവാൾ|vaidyar വൈദ്യർ|kunju കുഞ്ഞ്|kunjan കുഞ്ഞൻ"""


def _table(*blocks: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for block in blocks:
        for item in block.replace("\n", "").split("|"):
            item = item.strip()
            if not item:
                continue
            k, _, v = item.partition(" ")
            out[k.lower()] = v.strip()
    return out


DICT = _table(_PLACES, _WORDS, _NAMES_F, _NAMES_M, _SURNAMES)
_LETTERS = {k.lower(): v for k, v in LETTER_NAMES.items()}
_CHILLU = {"ന്‌": "ൻ"}
_END = (("ന്", "ൻ"), ("ല്", "ൽ"), ("ര്", "ർ"), ("ള്", "ൾ"), ("ണ്", "ൺ"))
_RULES = (("ee", "ii"), ("oo", "uu"), ("ou", "au"), ("th", "t"), ("dh", "d"), ("ck", "k"), ("c(?!h)", "k"), ("q", "k"), ("w", "v"),
          ("z", "j"), ("x", "ks"), ("f", "ph"))


def _rule_based(word: str) -> str:
    x = word.lower()
    for a, b in _RULES:
        x = re.sub(a, b, x)
    if len(x) > 3 and x.endswith("e"):
        x = x[:-1]                                   # silent final e
    out = sanscript.transliterate(x, sanscript.ITRANS, sanscript.MALAYALAM)
    for a, b in _END:                                # word-final consonants become chillu letters (രാമൻ, not രാമന്)
        if out.endswith(a):
            out = out[: -len(a)] + b
            break
    return out


def word_to_ml(w: str) -> str:
    key = w.lower().strip("'")
    if key in DICT:
        return DICT[key]
    if len(key) == 1 and key in _LETTERS:            # an initial: K -> കെ
        return _LETTERS[key]
    if w.isupper() and 2 <= len(w) <= 5:             # an acronym is spoken letter by letter
        return " ".join(_LETTERS.get(c, c) for c in key)
    return _rule_based(key)


def _number(m: re.Match) -> str:
    n = m.group(0)
    return ml_number(int(n)) if len(n) <= 4 else " ".join(ml_number(int(d)) for d in n)


def to_malayalam(text: str) -> str:
    """Latin words -> Malayalam script and digits -> number words. Text that is already Malayalam passes through unchanged."""
    text = re.sub(r"\d+", _number, text)
    return re.sub(r"[A-Za-z][A-Za-z'-]*", lambda m: word_to_ml(m.group(0)), text)


# ---------------------------------------------------------------- names are always kept in English letters
_ML_ANY = re.compile(r"[\u0d00-\u0d7f]")
_REV = {}
for _k, _v in DICT.items():
    _REV.setdefault(_v, _k)                                   # Malayalam spelling -> the English word we know for it
_REV_LETTER = {v: k.upper() for k, v in _LETTERS.items() if len(k) == 1}       # പി -> P
_CHILLU_PLAIN = (("ൻ", "ന്"), ("ൽ", "ല്"), ("ർ", "ര്"), ("ൾ", "ള്"), ("ൺ", "ണ്"))
_ITRANS_FIX = (("~n~n", "nj"), ("~n", "n"), ("Sh", "sh"), ("ch", "ch"), ("RR", "r"), ("R", "r"), ("N", "n"), ("T", "t"), ("D", "d"), ("L", "l"),
               ("S", "s"), ("A", "a"), ("I", "i"), ("U", "u"), ("E", "e"), ("O", "o"), ("M", "m"), ("H", "h"), ("aa", "a"), ("ii", "i"), ("uu", "u"))


def _itrans_word(w: str) -> str:
    from indic_transliteration import sanscript
    for a, b in _CHILLU_PLAIN:
        w = w.replace(a, b)
    out = sanscript.transliterate(w, sanscript.MALAYALAM, sanscript.ITRANS)
    for a, b in _ITRANS_FIX:
        out = out.replace(a, b)
    out = re.sub(r"[^A-Za-z]", "", out).lower()
    out = re.sub(r"(?<=[^aeiou])$", "", out)                  # a trailing virama sound adds nothing: "josaph" stays as spoken
    return out


def to_latin_name(text: str) -> str:
    """A name said or typed in Malayalam script -> English letters ("ഹിമ പി" -> "Hima P", "മേരി ജോസഫ്" -> "Mary Joseph"). Names are always kept in
    English letters in the app, whatever language the person is speaking. Known names use their usual spelling; others are sounded out."""
    if not _ML_ANY.search(text or ""):
        return text
    out = []
    for tok in text.split():
        if not _ML_ANY.search(tok):
            out.append(tok)
            continue
        core = tok.strip(".")
        if core in _REV_LETTER:
            out.append(_REV_LETTER[core] + ".")
            continue
        latin = _REV.get(core) or _itrans_word(core)
        out.append(latin.capitalize() if latin else core)
    return " ".join(out)
