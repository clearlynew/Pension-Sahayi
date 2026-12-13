"""Case classification. The LLM must return ONLY this JSON:
  {case_type, confidence, unclear, slots, reply_ml}
It is called with sanitised text only (no Aadhaar numbers/OTPs). If no API key is
configured, or the reply is not valid JSON, a deterministic keyword classifier
produces the same structure so the app keeps working offline.

Extra convention inside `slots`: "_queued": [case_type, ...] for a second problem
mentioned in the same utterance (the app handles one, queues the other)."""
from __future__ import annotations

import json
import logging
import os
import re
import contextvars
import time

import httpx

from . import metrics

CASE_TYPES = ["pension_stopped", "mustering_due", "doorstep_ended", "document_due", "pension_check", "complaint",
              "unsupported"]

SYSTEM_PROMPT = """You triage spoken requests from elderly Kerala welfare-pension holders (or their caregivers).
Input is a speech transcript in Malayalam, English, or a mix; accents vary. Transcripts may be misspelt.
Reply with ONLY one JSON object and nothing else:
{"case_type": one of ["pension_stopped","mustering_due","doorstep_ended","document_due","pension_check","complaint","unsupported"],
 "confidence": number 0..1,
 "unclear": true|false,
 "slots": {optional strings: pension_type, month_stopped, document, deadline, office, issue, since_when, desired_action, "_queued": [other case_types if a second problem is mentioned]},
 "reply_ml": "one short, polite Malayalam sentence, no question"}
Meanings: pension_stopped = pension not arriving/stopped; mustering_due = annual mustering / life certificate due;
doorstep_ended = home (doorstep) delivery ended, pension should go to bank; document_due = a document such as an income
certificate is due by a deadline; pension_check = asking whether this month's pension has come; complaint = complaint about an
office or official; unsupported = anything else. Use low confidence and unclear=true when unsure.
Only copy details actually said. Never output Aadhaar numbers, OTPs or passwords."""

_KW = {
    "pension_stopped": [r"നിന്നു", r"നിലച്ച", r"മുടങ്ങ", r"കിട്ടുന്നില്ല", r"കിട്ടിയില്ല", r"വരുന്നില്ല", r"ലഭിക്കുന്നില്ല",
                        r"stopped", r"not (received|getting|coming)", r"no pension", r"haven'?t (got|received)", r"suspend", r"സസ്പെൻ", r"കിട്ടാതാ",
                        r"പെൻഷൻ ഇല്ല", r"നിർത്തി", r"വന്നിട്ടില്ല", r"വന്നില്ല", r"കിട്ടിയിട്ടില്ല", r"ലഭിച്ചിട്ടില്ല", r"ലഭിച്ചില്ല",
                        # typed Malayalam ("Manglish"), spelled many ways
                        r"\bkitt\w*?ll?a\b", r"nilach", r"nilakk", r"mudang", r"muda?ngi",
                        r"nirth(i|u)", r"vann?(i|u)ll?a\b", r"varunn?ill?a", r"vanitt?ill?a", r"pension ill?a\b", r"pension (is )?not", r"since .*(month|week)",
                        r"not (been )?(credited|paid|deposited|transferred)", r"unpaid", r"haven'?t been paid",
                        # the general shape: a negative near a verb of receiving ("did not come", "have not got", "never received")
                        r"(not|n'?t|never)\s+(yet\s+|been\s+)?(got|get|getting|received|receive|come|came|coming|paid|credited|arrived)", r"no (money|payment|amount)", r"\bdelay(ed|s)?\b", r"\bmissing\b",
                        r"(not|n'?t|never).{0,20}\b(give|gave|giving|pay|paid|send|sent)\b.{0,20}pension"],
    "mustering_due": [r"ജീവൻ ?രേഖ", r"jeevan ?rekha", r"മസ്റ്റർ", r"മസ്റ്ററ", r"muster", r"life certificate", r"ജീവൻ പ്രമാണ", r"വാർഷിക", r"mast(e|a)ring", r"mustar", r"life (verification|proof)", r"jeevan ?pram", r"prove .{0,12}alive|\balive\b", r"biometric|finger ?print", r"വിരലടയാള", r"(annual|yearly|every year).{0,25}(verification|mustering|check)"],
    "doorstep_ended": [r"ഹോം ?ഡെലിവറി", r"home ?delivari", r"വീട്ടിൽ.{0,25}(എത്തിക്ക|എത്തിച്ച|എത്തിച്ചു)", r"veett?il.{0,25}(kitt|vann|thar|ethikk|ethicch)",
                       r"ബാങ്കിൽ പോ.{0,25}പെൻഷ(ൻ|ന്)", r"പെൻഷ(ൻ|ന്).{0,25}ബാങ്കിൽ പോ", r"(go|going|have to go|visit).{0,18}\bbank\b.{0,30}pension", r"pension.{0,30}\b(go|going|visit)\b.{0,18}\bbank\b",
                       r"വീട്ടിലെത്ത", r"വീട്ടിൽ എത്ത", r"വീട്ടിൽ (വന്ന്|തരു|കൊണ്ട)", r"ഡോർ ?സ്റ്റെപ്", r"door ?step", r"home delivery", r"deliver(y|ed) (at|to) (my )?home",
                       r"cooperative", r"സഹകരണ", r"ബാങ്കിലേക്ക്", r"bank transfer", r"veetil(e)? (vann|etti|thar)",
                       # the general shape: bringing / delivering / used to come, with home, house or door
                       r"(bring|bringing|brought|deliver|delivering|used to come|came to).{0,30}\b(home|house|door)", r"(home|house|door).{0,30}(bring|bringing|brought|deliver)",
                       r"വീട്ടിൽ.{0,25}(കൊണ്ടു|കൊണ്ട്)", r"veett?il.{0,25}kond(u|\b)",
                       r"(society|co-?operative|agent|collector).{0,40}(coming|bring|deliver|visit)", r"(handed|hand|handing).{0,15}\b(home|house|door)", r"(earlier|before|used to).{0,25}\b(home|house|door)\b"],
    "document_due": [r"സർട്ടിഫിക്കറ്റ്", r"വരുമാന", r"certificate", r"document", r"രേഖ", r"deadline", r"അവസാന തീയതി",
                     r"സമർപ്പിക്കണ", r"submit", r"sarttifikk?att", r"income cert"],
    "pension_check": [r"സ്റ്റാറ്റസ്", r"ലിസ്റ്റിൽ.{0,20}(പേര്|ഉണ്ടോ)", r"പേരുണ്ടോ", r"(my )?name.{0,15}(on|in) the (pension )?list", r"വന്നോ", r"എത്തിയോ", r"has my pension", r"pension come", r"(check|know|see|find out|whether|if|was|is) .*credited", r"credited\?", r"തിരച്ചിൽ", r"thirachil",
                      r"കിട്ടിയോ", r"vann?(o|oo|u o|ille)\b", r"kittiy?(o|oo)\b", r"(did|has|have) .*pension .*(come|arrive|reach|credit)", r"pension .*(arrived|reached)\b.*\?",
                      r"\b(is|was|has|have|did)\b.{0,14}\bpension\b.{0,14}\b(paid|come|came|credited|arrive|arrived)", r"\bcheck (my )?pension\b", r"\bpension (status|paid)\b",
                      r"\b(did|has|have|is|was)\b.{0,12}\b(money|amount|payment)\b.{0,12}\b(come|came|credited|paid|arrive|arrived|in)\b",
                      r"\b(see|know|check|find out|tell me|let me know)\b\s+(if|whether).{0,25}\b(pension|money).{0,18}\b(paid|come|came|credited|arrived)"],
    "complaint": [r"തള്ളി", r"നിരസിച്ച", r"reject(ed)?\b", r"പരാതി", r"complain", r"മോശം", r"officer", r"ഓഫീസർ", r"ഉദ്യോഗസ്ഥ", r"പെരുമാറ്റ", r"ആരും ശ്രദ്ധി", r"parath?i", r"paraath?i",
                  r"nobody (replies|responds|helps|listens)", r"(no|not) (reply|response|responding|replying)", r"മറുപടി (തരുന്നില്ല|ഇല്ല|കിട്ടുന്നില്ല)", r"ശ്രദ്ധിക്കുന്നില്ല", r"മോശമായി", r"പെരുമാറി", r"against the (secretary|officer|clerk|office)", r"\brude\b", r"misbehav|behav(ed|iour)", r"\b(insult|shout|ignor)\w*", r"unhappy|not happy|dissatisfied|\bstaff\b", r"refus(ed|al)", r"(won'?t|will not|didn'?t|did not|not) (help|listen|respond|reply)"],
}


def rule_classify(text: str) -> dict:
    from . import kwnorm
    from . import phrasebook as pb                    # verified regional phrases add to the score of the situation they belong to
    t, extra = text.lower(), kwnorm.additions(text).lower()

    def score(s: str) -> dict:
        return {k: sum(1 for p in pats if re.search(p, s)) + pb.count(k, s) for k, pats in _KW.items()} if s else dict.fromkeys(_KW, 0)
    # the sentence as said, and the same sentence in the forms the rules know (typed Malayalam in Malayalam script, loanwords in English,
    # "credit aayilla" as "not credited"): each situation takes the better of the two, so one word is never counted twice
    a, b = score(t), score(extra)
    scores = {k: max(a[k], b[k]) for k in _KW}
    # "has it come?" questions beat "not coming" only when phrased as a question
    # "stopped / not coming" and "submit / certificate" words appear in many sentences, so on a tie a more specific case wins
    order = ["mustering_due", "doorstep_ended", "complaint", "pension_check", "document_due", "pension_stopped"]
    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], order.index(kv[0])))
    top, top_n = ranked[0]
    second, second_n = ranked[1]
    if second in ("pension_stopped", "document_due") and top not in ("pension_stopped", "document_due") and second_n == top_n:
        second_n = top_n - 1                       # a tie with a generic word group is not a real tie
    if top == "doorstep_ended" and second == "pension_stopped":
        second_n = 0                               # "home delivery stopped" says "stopped" about the delivery, not about a second problem
    if top_n == 0:
        return {"case_type": "unsupported", "confidence": 0.3, "unclear": True, "slots": {}, "reply_ml": ""}
    conf = 0.9 if top_n > second_n else 0.6
    slots: dict = {}
    if second_n > 0 and top_n > second_n:
        slots["_queued"] = [second]
        conf = 0.85
    return {"case_type": top, "confidence": conf, "unclear": conf < 0.75, "slots": slots, "reply_ml": ""}


def _extract_json(s: str) -> dict | None:
    """The last well-formed JSON object in the reply (a model that reasons aloud may write braces before its answer)."""
    s = s or ""
    spans, depth, start = [], 0, None
    for k, ch in enumerate(s):
        if ch == "{":
            if depth == 0:
                start = k
            depth += 1
        elif ch == "}" and depth:
            depth -= 1
            if depth == 0 and start is not None:
                spans.append((start, k + 1))
    for a, b in reversed(spans):
        try:
            d = json.loads(s[a:b])
            if isinstance(d, dict):
                return d
        except Exception:
            continue
    return None


def validate(d: dict | None) -> dict | None:
    if not isinstance(d, dict) or set(d) < {"case_type", "confidence", "unclear", "slots", "reply_ml"}:
        return None
    if d["case_type"] not in CASE_TYPES:
        return None
    try:
        d["confidence"] = max(0.0, min(1.0, float(d["confidence"])))
    except Exception:
        return None
    d["unclear"] = bool(d["unclear"])
    d["slots"] = d["slots"] if isinstance(d["slots"], dict) else {}
    d["reply_ml"] = str(d["reply_ml"] or "")[:300]
    q = d["slots"].get("_queued")
    d["slots"]["_queued"] = [x for x in q if x in CASE_TYPES and x != "unsupported"] if isinstance(q, list) else []
    return d


_THINKING = re.compile(r"gpt-oss|deepseek-r1|\br1\b|reason|think|\bo[13]\b|qwq", re.I)


def _timeout() -> float:
    """Seconds to wait for the model (LLM_TIMEOUT, default 12, 5 to 60). Slower models, such as Amazon Nova Pro on Bedrock, may need more."""
    try:
        return max(5.0, min(float(os.environ.get("LLM_TIMEOUT") or 12), 60.0))
    except ValueError:
        return 12.0


def _max_tokens(boost: int = 1) -> int:
    """Reply size limit. LLM_MAX_TOKENS wins; otherwise 400, or 1500 for models that think before answering (their thinking counts against
    the limit, so a small one cuts the answer off). A retry after an unusable reply doubles it (up to 4000)."""
    model = os.environ.get("LLM_MODEL") or os.environ.get("BEDROCK_MODEL_ID") or ""
    try:
        base = int(os.environ.get("LLM_MAX_TOKENS") or (1500 if _THINKING.search(model) else 800))   # Malayalam takes many tokens per word
    except ValueError:
        base = 800
    return max(100, min(base * boost, 4000))


def _call_anthropic(text: str, system: str | None = None, boost: int = 1) -> str:
    r = httpx.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01", "content-type": "application/json"},
        json={"model": (os.environ.get("LLM_MODEL") or "claude-haiku-5-5"), "max_tokens": _max_tokens(boost), "system": system or SYSTEM_PROMPT,
              "messages": [{"role": "user", "content": text[:1000]}]}, timeout=_timeout())
    r.raise_for_status()
    return "".join(b.get("text", "") for b in r.json().get("content", []))


def _call_groq(text: str, system: str | None = None, boost: int = 1) -> str:
    """Groq's OpenAI-compatible API (open-weight models such as Llama)."""
    r = httpx.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": "Bearer " + os.environ["GROQ_API_KEY"]},
        json={"model": (os.environ.get("LLM_MODEL") or "llama-3.3-70b-versatile"), "temperature": 0, "max_tokens": _max_tokens(boost),
              "response_format": {"type": "json_object"},
              "messages": [{"role": "system", "content": system or SYSTEM_PROMPT}, {"role": "user", "content": text[:1000]}]}, timeout=_timeout())
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


_bedrock_clients: dict = {}


def _call_bedrock(text: str, system: str | None = None, boost: int = 1) -> str:
    """AWS Bedrock Converse API (uses your AWS credits). Set BEDROCK_MODEL_ID to a model or inference-profile
    id enabled in your account/region; credentials come from the usual AWS env vars / profile."""
    import boto3  # lazy: only needed for this provider
    from botocore.config import Config
    # docker-compose passes unset keys through as EMPTY strings; botocore then tries an empty bearer token / key instead of
    # the server's instance role, and every call fails with IncompleteSignatureException. An empty key means "not set".
    for k in ("AWS_BEARER_TOKEN_BEDROCK", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        if k in os.environ and not os.environ[k].strip():
            del os.environ[k]
    key = (os.environ.get("AWS_REGION") or "us-east-1", _timeout())
    client = _bedrock_clients.get(key)
    if client is None:                  # kept and reused: a new client means a new secure connection, which alone can take seconds
        client = _bedrock_clients[key] = boto3.client(
            "bedrock-runtime", region_name=key[0],
            config=Config(read_timeout=key[1], connect_timeout=5, retries={"total_max_attempts": 1}, tcp_keepalive=True))   # one try: a retry doubles the wait
    out = client.converse(
        modelId=os.environ["BEDROCK_MODEL_ID"], system=[{"text": system or SYSTEM_PROMPT}],
        messages=[{"role": "user", "content": [{"text": text[:1000]}]}],
        inferenceConfig={"maxTokens": _max_tokens(boost), "temperature": 0})
    return "".join(b.get("text", "") for b in out["output"]["message"]["content"])


log = logging.getLogger("pension_sahayi.llm")


def ping() -> dict:
    """One real call to the configured provider, to show whether it truly works (used by /api/health?deep=1)."""
    prov = provider()
    if not prov:
        return {"provider": None, "ok": False, "error": "no provider configured"}
    try:
        out = validate(_ask_json(prov, "എന്റെ പെൻഷൻ രണ്ട് മാസമായി കിട്ടുന്നില്ല"))
        r = {"provider": prov, "ok": bool(out), "case_type": out and out["case_type"],
             "error": None if out else "reply was not the expected JSON", "max_tokens": _max_tokens()}
        if out:       # the second job the model does: reading a spoken "change X to Y" against the letter's details
            e = parse_edit("I want my full name at the end of the letter instead of just Mary, I want it to be Mary Joseph", {"name": "Mary"})
            r["edit_ok"] = bool(e and e["y"].lower() == "mary joseph")
            r["edit_result"] = e
        return r
    except Exception as e:
        return {"provider": prov, "ok": False, "error": f"{type(e).__name__}: {str(e)[:300]}"}


PROVIDERS = {"anthropic": _call_anthropic, "groq": _call_groq, "bedrock": _call_bedrock}


_down_until = 0.0     # after a timeout or a lost connection the model is skipped for a minute, so one reply never waits on it twice


_slow_in_a_row = 0


def _unreachable(e: Exception) -> bool:
    """The service could not be reached at all (connection refused or never answered the connection): skip it at once."""
    n = type(e).__name__
    return isinstance(e, (httpx.ConnectError, httpx.ConnectTimeout)) or "Connect" in n


def _slow(e: Exception) -> bool:
    n = type(e).__name__
    return isinstance(e, (TimeoutError, httpx.TimeoutException)) or "Timeout" in n


def _ask_json(prov: str, text: str, system: str | None = None) -> dict | None:
    """Ask the model for a JSON answer. If the reply has no usable JSON (often a thinking model cut off by the token limit), ask once more with
    double the room. Network or credential errors are not retried; they propagate to the caller, which logs them and uses the word rules."""
    global _down_until, _slow_in_a_row
    if time.time() < _down_until:
        raise RuntimeError("the model is paused after a timeout; the word rules answer for now")
    call = PROVIDERS[prov]
    priv = _private()
    text = priv.mask(text)
    try:
        d = _extract_json(call(text) if system is None else call(text, system))
    except Exception as e:
        _slow_in_a_row = _slow_in_a_row + 1 if _slow(e) and not _unreachable(e) else 0
        if _unreachable(e) or _slow_in_a_row >= 2:    # one slow answer (a long letter edit) is not an outage; two in a row, or no connection, is
            _down_until, _slow_in_a_row = time.time() + 60, 0
        raise
    _slow_in_a_row = 0
    if d is None:
        log.info("LLM reply had no usable JSON; retrying once with a larger limit (%s tokens)", _max_tokens(2))
        try:
            d = _extract_json(call(text, system, 2))
        except TypeError:                       # a stand-in provider without the extra argument (tests)
            d = None
    return priv.unmask(d)


# Demo switch "AI model: off" (Settings, per person): while it is set for the request being answered, no model is asked and the word
# rules answer, so a judge can see the same case finish without the model. Other people's conversations are not affected.
off_for_this_request: contextvars.ContextVar[bool] = contextvars.ContextVar("llm_off", default=False)


# ---- privacy: nothing that identifies the person reaches the model. The request being answered names a function giving this person's saved
# private details (backend/flow.py, private_values); every text sent is masked: those details (whole, and their longer words), Aadhaar
# numbers, phone and account numbers (5+ digits), e-mail addresses. Each becomes a placeholder such as [NAME1] and the model's answer gets
# the real value back, so name questions, letter edits and translations work as before.
private_source: contextvars.ContextVar = contextvars.ContextVar("llm_private", default=None)
COMMON = {"pension", "municipality", "corporation", "panchayat", "grama", "village", "office", "district", "the", "and", "of",
          "akshaya", "centre", "center", "bank", "branch", "post", "nagar", "road", "street", "east", "west", "north", "south"}


class Private:
    def __init__(self, values: list | None = None):
        self.back: dict[str, str] = {}
        self.ids: dict[str, str] = {}
        self.items: list[tuple[str, str]] = []
        seen = set()
        for kind, v in values or []:
            parts = [v] + [w for w in re.split(r"[\s,.]+", v) if len(w) >= 3 and w.lower() not in COMMON]
            for x in parts:
                if x.lower() not in seen:
                    seen.add(x.lower())
                    self.items.append((kind, x))
        self.items.sort(key=lambda kv: -len(kv[1]))              # longest first: "Mary Joseph" before "Mary"

    def _ph(self, kind: str, value: str) -> str:
        key = value.lower()
        if key not in self.ids:
            n = sum(1 for p in self.back if p.startswith("[" + kind)) + 1
            self.ids[key] = f"[{kind}{n}]"
            self.back[self.ids[key]] = value
        return self.ids[key]

    def mask(self, text: str) -> str:
        for kind, v in self.items:
            text = re.sub(r"(?<![\w\u0d00-\u0d7f])" + re.escape(v) + r"(?![\w\u0d00-\u0d7f])", lambda m, k=kind: self._ph(k, m[0]), text, flags=re.IGNORECASE)
        text = re.sub(r"\S+@\S+\.\w+", lambda m: self._ph("EMAIL", m[0]), text)
        text = re.sub(r"(?<![0-9\u0d66-\u0d6f])[0-9\u0d66-\u0d6f]{4}[ -]?[0-9\u0d66-\u0d6f]{4}[ -]?[0-9\u0d66-\u0d6f]{4}(?![0-9\u0d66-\u0d6f])",
                      lambda m: self._ph("NUM", m[0]), text)
        return re.sub(r"[0-9\u0d66-\u0d6f]{5,}", lambda m: self._ph("NUM", m[0]), text)

    def unmask(self, obj):
        if isinstance(obj, str):
            return re.sub(r"\[(?:NAME|PLACE|DATE|NUM|EMAIL)\d+\]", lambda m: self.back.get(m[0], m[0]), obj)
        if isinstance(obj, dict):
            return {k: self.unmask(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self.unmask(v) for v in obj]
        return obj


def _private() -> Private:
    src = private_source.get()
    try:
        return Private(src() if src else [])
    except Exception as e:                       # never let a lookup problem send the text unmasked: mask the numbers at least
        log.warning("private details lookup failed (%s)", type(e).__name__)
        return Private([])


def provider() -> str | None:
    """LLM_PROVIDER wins; otherwise the first provider that has credentials; None -> keyword classifier."""
    if off_for_this_request.get():
        return None
    p = os.environ.get("LLM_PROVIDER", "").lower()
    if p in PROVIDERS:
        return p
    if os.environ.get("GROQ_API_KEY"):
        return "groq"
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    if os.environ.get("BEDROCK_MODEL_ID"):
        return "bedrock"
    return None


def classify(text: str) -> dict:
    prov = provider()
    if prov:
        try:
            out = validate(_ask_json(prov, text))
            if out and out["case_type"] == "unsupported":
                # The model is not sure. On a frozen new set (tests/fresh_corpus.py, 9 Dec 2026) asking the keyword rules next took
                # Nova Pro from 58 to 63 of 72 pension problems, with no off-topic sentence wrongly taken.
                rules = rule_classify(text)
                if rules["case_type"] != "unsupported":
                    rules["source"] = "rules"
                    metrics.event("model unsure, keywords used")
                    return rules
            if out:
                out["source"] = prov
                metrics.event("understood: " + prov)
                return out
        except Exception as e:
            log.warning("LLM provider %s failed (%s: %s); using keyword classifier", prov, type(e).__name__, str(e)[:200])
            metrics.event("model failed, keywords used")
    out = rule_classify(text)
    out["source"] = "rules"
    metrics.event("understood: keyword rules")
    return out


INTENT_PROMPT = """An elderly Kerala pensioner answers a voice assistant in Malayalam, English, or Manglish (Malayalam in English letters).
You get the assistant's last message and the user's reply. Decide what the reply means. Reply with ONLY JSON:
{"intent": "yes" | "no" | "change" | "keep" | "back" | "unclear"}
yes = agrees / go ahead / send it (e.g. അതെ, ശരി, ayyicho, അയച്ചോ, ഓക്കെ). no = refuses / cancel / don't.
change = wants to modify something. keep = wants NO changes to what was shown. back = wants to go back / undo.
unclear = anything else, a different topic, or a name/detail rather than an answer."""


NAME_PROMPT = """The user was asked for a person's name by a voice assistant (Malayalam/English, speech-to-text, may be messy).
Extract ONLY the person's name exactly as said, without titles or filler. If the reply is a comment, a question or does not
contain a name, return null. Reply with ONLY JSON: {"name": "<name>" | null}"""


def extract_name(text: str) -> str | None:
    """LLM fallback for name answers that are wrapped in a sentence. None if unavailable or no name."""
    prov = provider()
    if not prov:
        return None
    try:
        name = (_ask_json(prov, text[:200], NAME_PROMPT) or {}).get("name")
        if isinstance(name, str) and 1 < len(name) <= 60 and len(name.split()) <= 5 and not any(c.isdigit() for c in name):
            return name.strip()
    except Exception as e:
        log.warning("LLM name extraction failed (%s: %s)", type(e).__name__, str(e)[:200])
    return None


TRANSLATE_PROMPT = """You translate one short line that a pensioner wants added to a formal letter to a Kerala local-body office.
Translate it faithfully into {lang}. Keep personal names, numbers, dates and place names unchanged. Do not add or remove facts.
Reply with ONLY JSON: {{"t": "<translation>"}}"""


def translate(text: str, target: str) -> str | None:
    """Translate a short free-text line to "ml" or "en" with the configured model. None if no model is set or it fails;
    the caller then keeps the text as typed (and tells the person it was not translated)."""
    prov = provider()
    if not prov or not text.strip():
        return None
    lang = "Malayalam (Malayalam script)" if target == "ml" else "English"
    try:
        t = (_ask_json(prov, text[:500], TRANSLATE_PROMPT.format(lang=lang)) or {}).get("t")
        if isinstance(t, str) and 0 < len(t) <= 700:
            return t.strip()
    except Exception as e:
        log.warning("LLM translation failed (%s: %s)", type(e).__name__, str(e)[:200])
    return None


PAGE_PROMPT = """You help an elderly Kerala welfare pensioner understand a web page about their pension. Names, numbers and places in the page
have been replaced by […] or #, so never guess them, and never write "#" or "[…]" yourself: say "the date on the page",
"the number on the page" or "the name on the page" instead. In at most two short, plain sentences say what the page shows about the pension
and what the person should do next. Write it in English ("en") and in simple Malayalam script ("ml").
Then say which problem it shows, as "case_type": one of pension_stopped, mustering_due, document_due, doorstep_ended, pension_check, none.
Reply with ONLY JSON: {"en": "...", "ml": "...", "case_type": "..."}"""
PAGE_CASES = {"pension_stopped", "mustering_due", "document_due", "doorstep_ended", "pension_check", "none"}


def explain_page(masked_text: str) -> dict | None:
    """A plain explanation of a (masked) web page. None with no model, or if the model fails or answers out of shape."""
    prov = provider()
    if not prov or not masked_text.strip():
        return None
    try:
        d = _ask_json(prov, masked_text[:1000], PAGE_PROMPT) or {}
    except Exception as e:
        log.warning("LLM page explanation failed (%s: %s)", type(e).__name__, str(e)[:200])
        return None
    en, ml, ct = d.get("en"), d.get("ml"), d.get("case_type")
    if not (isinstance(en, str) and isinstance(ml, str) and en.strip() and ml.strip()) or len(en) > 500 or len(ml) > 700:
        return None
    return {"en": en.strip(), "ml": ml.strip(), "case_type": ct if ct in PAGE_CASES and ct != "none" else None}


EDIT_PROMPT = """A pensioner is reviewing a formal letter and told you in their own words what to change. Decide whether it is a REPLACEMENT request.
You are given the letter's own details (name, office, issue and so on) after "LETTER DETAILS". The text to replace ("x") must be something that is
in those details (copy it exactly as written there), or empty if they only mean "the name at the end / the signature".
"y" is the NEW text only: no location words, no "I want", no "instead of".
Reply with ONLY JSON: {"x": "<existing text or empty>", "y": "<new text>", "at_end": true|false}
(at_end is true if they mean the name at the end of the letter / the signature).
If they want something ADDED, or it is not a replacement, reply {"x": null}.
Examples:
"I want my full name at the end instead of just Mary, I want it to be Mary Joseph" -> {"x": "Mary", "y": "Mary Joseph", "at_end": true}
"make it four months not three" -> {"x": "three months", "y": "four months", "at_end": false}
"add that I am 75 years old" -> {"x": null}"""


def parse_edit(text: str, details: dict | None = None) -> dict | None:
    """Model fallback for change requests the word rules could not read. `details` are the letter's own values (name, office...),
    so the model can say what "just Mary" refers to. None if there is no model, or it is an addition."""
    prov = provider()
    if not prov:
        return None
    ctx = "; ".join(f"{k}: {v}" for k, v in (details or {}).items() if v)
    try:
        d = _ask_json(prov, f"LETTER DETAILS: {ctx or 'none'}\nSAID: {text[:300]}", EDIT_PROMPT) or {}
        if d.get("x") is None or not isinstance(d.get("y"), str) or not d["y"].strip() or len(d["y"]) > 80:
            log.info("LLM edit parsing: the model did not return a replacement (%s)", str(d)[:120])
            return None
        return {"x": str(d.get("x") or "").strip(), "y": d["y"].strip(), "at_end": bool(d.get("at_end")), "loose": True}
    except Exception as e:
        log.warning("LLM edit parsing failed (%s: %s)", type(e).__name__, str(e)[:200])
    return None


LETTER_REQUEST_PROMPT = """A pensioner in Kerala is reviewing a formal letter to a government office and told you, in their own words, what they want done to it
(it may be Malayalam, English, or Malayalam typed in English letters). You are given the letter's own details after "LETTER DETAILS".
Decide which one it is and reply with ONLY JSON:
1. REPLACE a word or phrase that is in the letter: {"op": "replace", "x": "<existing text, copied exactly from the details, or empty if they mean the name at the end / signature>", "y": "<new text only>", "at_end": true|false}
2. ADD something to the letter (a fact, a request, a remark, or a question they want the office to look into): {"op": "add", "en": "<English>", "ml": "<Malayalam>"}  (write the English first)
   Write ml and en as the same one or two short, polite, formal sentences in the first person, as they would appear in the letter.
   Turn instructions and questions into statements or requests ("also mention X" -> say X; "could Y also be the problem?" -> "Y may also be a reason; please check it").
   Use ONLY what they said or clearly meant. Never invent names, dates, numbers or facts. No greetings or sign-off.
3. Neither (nothing to change, or you cannot tell what they want): {"op": "none"}
Examples:
"change Mary to Mary Joseph at the end" -> {"op": "replace", "x": "Mary", "y": "Mary Joseph", "at_end": true}
"mention that my husband died last year" -> {"op": "add", "ml": "എന്റെ ഭർത്താവ് കഴിഞ്ഞ വർഷം മരിച്ചു.", "en": "My husband passed away last year."}
"birth date difference could also be the problem right?" -> {"op": "add", "ml": "ജനനത്തീയതിയിലെ വ്യത്യാസവും കാരണമാകാം; ദയവായി പരിശോധിക്കണം.", "en": "The difference in the birth date may also be a reason; please check it."}
"it's fine" -> {"op": "none"}"""


def letter_request(text: str, details: dict | None = None) -> dict | None:
    """The model's reading of what the person wants done to the letter: a replacement, an addition worded in both languages, or neither.
    None when there is no model, it fails, or it cannot tell (the word rules then have the last word)."""
    prov = provider()
    if not prov or not (text or "").strip():
        return None
    ctx = "; ".join(f"{k}: {v}" for k, v in (details or {}).items() if v)
    try:
        d = _ask_json(prov, f"LETTER DETAILS: {ctx or 'none'}\nSAID: {text[:400]}", LETTER_REQUEST_PROMPT) or {}
    except Exception as e:
        log.warning("LLM letter request failed (%s: %s)", type(e).__name__, str(e)[:200])
        return None
    op = d.get("op")
    if op == "replace" and isinstance(d.get("y"), str) and d["y"].strip() and len(d["y"]) <= 80:
        return {"op": "replace", "x": str(d.get("x") or "").strip(), "y": d["y"].strip(), "at_end": bool(d.get("at_end")), "loose": True}
    if op == "add":
        ml, en = d.get("ml"), d.get("en")
        if isinstance(en, str) and 0 < len(en.strip()) <= 500 and re.search(r"[A-Za-z]", en):
            good_ml = isinstance(ml, str) and 0 < len(ml.strip()) <= 500 and re.search(r"[\u0d00-\u0d7f]", ml)
            return {"op": "add", "ml": ml.strip() if good_ml else None, "en": en.strip()}      # a weaker model may fail the Malayalam line: the caller copes
    log.info("LLM letter request: no usable change (%s)", str(d)[:120])
    return None


def intent(text: str, last_message: str) -> str | None:
    """LLM fallback when the word lists cannot read a yes/no answer. None if unavailable."""
    prov = provider()
    if not prov:
        return None
    try:
        out = _ask_json(prov, f"Assistant said: {last_message[-300:]}\nUser replied: {text[:200]}", INTENT_PROMPT)
        i = (out or {}).get("intent")
        return i if i in ("yes", "no", "change", "keep", "back") else None
    except Exception as e:
        log.warning("LLM intent check failed (%s: %s)", type(e).__name__, str(e)[:200])
        return None


INTERP_PROMPT = """You help an elderly Kerala pensioner (Malayalam, English or Manglish, from speech-to-text) use a pension assistant.
Their message was NOT a new pension problem. Decide what they want. You get their saved cases (with letter ids) and the last few
chat messages. Reply with ONLY JSON:
{"action": "open_letter" | "status" | "mark_replied" | "mark_resolved" | "continue" | "help" | "smalltalk" | "none",
 "letter_id": integer or null, "case_id": integer or null, "reply_ml": string}
open_letter = wants to see/send/change a letter ("my earlier letter", "the one you wrote"). status = asks how a case or letter is going.
mark_replied = says the office replied. mark_resolved = says money arrived / issue fixed. continue = wants to carry on with what was
in progress. help = asks what you can do. smalltalk = greeting/thanks (put one short Malayalam sentence, no question, in reply_ml).
Use ONLY ids from saved_cases. 'earlier/previous/that' means the most relevant item there. Never invent facts. Otherwise action none."""

_ACTIONS = {"open_letter", "status", "mark_replied", "mark_resolved", "continue", "help", "smalltalk"}


def interpret(text: str, memory: list, recent: list) -> dict | None:
    """Understand a free-form message using the user's saved cases and recent chat (kept only on their device).
    The caller validates ids and performs the action; the LLM never acts by itself. None if unavailable/unsure."""
    prov = provider()
    if not prov:
        return None
    try:
        payload = json.dumps({"saved_cases": memory, "recent_messages": recent[-6:], "user_message": text[:300]}, ensure_ascii=False)
        out = _ask_json(prov, payload, INTERP_PROMPT) or {}
        if out.get("action") not in _ACTIONS:
            return None
        for k in ("letter_id", "case_id"):
            out[k] = out[k] if isinstance(out.get(k), int) else None
        reply = str(out.get("reply_ml") or "")
        out["reply_ml"] = reply[:160] if "?" not in reply and "؟" not in reply else ""
        return out
    except Exception as e:
        log.warning("LLM interpret failed (%s: %s)", type(e).__name__, str(e)[:200])
        return None


UNDERSTAND_PROMPT = """You are the language understanding part of a Malayalam voice assistant for elderly Kerala pensioners. Replies come from
speech-to-text in Malayalam, English or Manglish and may be messy, indirect or off-topic. You get: the assistant's last message, what
it is waiting for ("expecting"), the user's saved cases, recent chat, and the user's reply. Work out what the user MEANS.
Reply with ONLY JSON:
{"intent": one of
  "yes" | "no" | "change" (wants to modify something) | "keep" (wants no changes) | "back" (previous step / undo) |
  "cancel" (stop what we're doing / start over) | "answer" (they gave the requested detail, possibly inside a sentence) |
  "question" (they ask what the question means or how to answer) | "new_problem" (they describe a pension problem) |
  "status" | "open_letter" | "mark_replied" | "mark_resolved" | "help" | "smalltalk" | "unclear",
 "value": the requested detail alone, cleaned (a name, place, date, short phrase), or null,
 "case_type": one of ["pension_stopped","mustering_due","doorstep_ended","document_due","pension_check","complaint"] or null,
 "letter_id": integer or null, "case_id": integer or null, "reply_ml": "one short Malayalam sentence, no question" (smalltalk only, else "")}
If "expecting" lists choices, the user is picking one: use intent "answer" and put EXACTLY one of the listed keys in "value",
whatever the wording, language or accent (the closest meaning wins; repeating the question's own words counts).
Prefer the most helpful reading; indirect agreement ("go ahead", "ayyicho", "ശരി ആക്കിക്കോ") is yes. Use ids only from saved_cases.
Never invent facts. If you truly cannot tell, use unclear."""

U_INTENTS = {"yes", "no", "change", "keep", "back", "cancel", "answer", "question", "new_problem", "status", "open_letter",
             "mark_replied", "mark_resolved", "help", "smalltalk"}
U_CASES = {"pension_stopped", "mustering_due", "doorstep_ended", "document_due", "pension_check", "complaint"}


def understand(text: str, brief: dict, memory: list, recent: list) -> dict | None:
    """Read any user reply in context. The caller validates and performs the action; None if unavailable/unclear."""
    prov = provider()
    if not prov:
        return None
    try:
        payload = json.dumps({"assistant_last_message": brief.get("assistant_question", ""), "expecting": brief.get("expecting"),
                              "saved_cases": memory, "recent_messages": recent[-6:], "user_reply": text[:300]}, ensure_ascii=False)
        out = _ask_json(prov, payload, UNDERSTAND_PROMPT) or {}
        if out.get("intent") not in U_INTENTS:
            return None
        v = out.get("value")
        out["value"] = str(v).strip()[:120] if isinstance(v, (str, int)) and str(v).strip() else None
        out["case_type"] = out.get("case_type") if out.get("case_type") in U_CASES else None
        for k in ("letter_id", "case_id"):
            out[k] = out[k] if isinstance(out.get(k), int) else None
        reply = str(out.get("reply_ml") or "")
        out["reply_ml"] = reply[:160] if "?" not in reply else ""
        out["action"] = out["intent"]            # same shape run_interp() understands
        return out
    except Exception as e:
        log.warning("LLM understand failed (%s: %s)", type(e).__name__, str(e)[:200])
        return None


# ---- context for the model: a short domain brief and the native-speaker-verified regional phrases (backend/phrasebook.py)
def _with_context() -> None:
    from . import phrasebook
    full, light = phrasebook.prompt_block(), phrasebook.prompt_block(with_brief=False)       # the short yes/no check does not need the brief
    for name, block in (("SYSTEM_PROMPT", full), ("INTERP_PROMPT", full), ("UNDERSTAND_PROMPT", full), ("INTENT_PROMPT", light)):
        globals()[name] = globals()[name].rstrip() + block


_with_context()
