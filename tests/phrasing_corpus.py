"""A few hundred ways people really say things, generated from templates, with the answer each one should get.

Used by tests/test_phrasing.py, and as a report:   python -m tests.phrasing_report
When someone finds a phrasing the app misreads, add ONE line here (or one template) and run the report: the fix goes in the technique,
not in a pattern for that sentence."""
from __future__ import annotations

import itertools

# ---------------------------------------------------------------- "change X to Y"
PAIRS = [("Mary", "Mary Joseph"), ("Kunjamma", "Kunjamma Devi"), ("three months", "four months"), ("late", "delayed"),
         ("Thrissur", "Kozhikode"), ("the panchayat office", "the municipality office")]
NAME_PAIRS = PAIRS[:2]
EN_CHANGE = [
    "change {x} to {y}", "replace {x} with {y}", "please change {x} to {y}", "can you change {x} to {y}", "change it from {x} to {y}",
    "change {x} into {y}", "I want to change {x} to {y}", "{y} instead of {x}", "put {y} instead of {x}", "write {y} instead of {x}",
    "write {y} instead of just {x}", "use {y} instead of {x}", "I want it to be {y} instead of {x}", "I want it to be {y} instead of just {x}",
    "please make it {y} instead of {x}", "I want {y} not {x}", "it should be {y} not {x}", "it should say {y} not just {x}",
    "it says {x} but it should say {y}", "it says {x}, make it {y}", "it says {x} but I want {y}", "the letter says {x}, I want it to be {y}",
    "{x} is wrong, it should be {y}", "{x} is wrong, please write {y}", "not {x}, {y}", "I meant {y}, not {x}",
    "instead of just {x} I want it to be {y}", "instead of {x}, I want {y}", "instead of {x} please put {y}",
    "my full name should be {y} instead of {x}", "change {x} to {y} please", "edit {x} to {y}", "update {x} to {y}", "correct {x} to {y}", "can we replace {x} by {y}",
]
LOCATIONS = ["", " at the end", " at the end of the letter", " in the signature"]
# sentences that only make sense for the name at the end (the old value is known from the letter, so it need not be said)
EN_NAME_AT_END = [
    "I want my full name at the end of the letter instead of just {x} I want it to be {y}.",
    "I want my full name at the end of the letter instead of just {x}, I want it to be {y}",
    "the name at the end should say {y} not just {x}",
    "at the end of the letter it says {x} but make it {y}",
    "sign it as {y}", "make the signature {y}", "the signature should say {y}", "the name at the end should be {y}",
]
ML_CHANGE = [
    "{x} മാറ്റി {y} ആക്കൂ", "{x} മാറ്റി {y} ആക്കണം", "{x}-ന് പകരം {y} ആക്കൂ", "{x} മാറ്റി {y} എന്ന് എഴുതൂ", "{x} മാറ്റി {y}",
    "{x} maatti {y} aakku", "{x} maatti {y} aakkanam", "{x} maatti {y} ezhuthu", "{x} mati {y} akku",
]
ML_PAIRS = [("മേരി", "മേരി ജോസഫ്"), ("കുഞ്ഞമ്മ", "കുഞ്ഞമ്മ ദേവി"), ("മൂന്ന് മാസം", "നാല് മാസം")]
MG_PAIRS = [("mary", "mary joseph"), ("kunjamma", "kunjamma devi"), ("moonu maasam", "naalu maasam")]
GLUED = [("changeMarytoMaryJoseph", "Mary", "Mary Joseph"), ("replaceLatetoDelayed", "Late", "Delayed"), ("changeMarytoMary Joseph", "Mary", "Mary Joseph")]
NOT_CHANGE = ["I am 75 years old", "please reply before the festival", "I live alone and cannot travel", "my son helps me with this",
              "add that the pension is my only income", "I want a reply instead of waiting"]


def change_cases() -> list[tuple[str, str, str, bool | None, str]]:
    """(group, text, expected x, expected at_end or None for 'don't care', expected y)"""
    out = []
    for (x, y), tpl, loc in itertools.product(PAIRS, EN_CHANGE, LOCATIONS):
        if loc and (x, y) not in NAME_PAIRS:
            continue                                       # "at the end" only makes sense for the name
        out.append(("en", tpl.format(x=x, y=y) + loc, x, True if loc else None, y))
    for (x, y), tpl in itertools.product(NAME_PAIRS, EN_NAME_AT_END):
        out.append(("en_name_at_end", tpl.format(x=x, y=y), x if "{x}" in tpl else None, True, y))
    for (x, y), tpl in itertools.product(ML_PAIRS, ML_CHANGE[:5]):
        out.append(("ml", tpl.format(x=x, y=y), x, None, y))
    for (x, y), tpl in itertools.product(MG_PAIRS, ML_CHANGE[5:]):
        out.append(("manglish", tpl.format(x=x, y=y), x, None, y))
    for text, x, y in GLUED:
        out.append(("glued", text, x, None, y))
    return out


# ---------------------------------------------------------------- yes / no / change / back
YES = ["yes", "yeah", "yep", "yes please", "yeah sure", "sure", "ok", "okay", "ok send it", "go ahead", "send it", "that's right", "that is correct",
       "correct", "right", "sounds good", "fine", "alright", "of course", "yes it's fine", "yes that's fine", "please do", "do it",
       "ശരി", "അതെ", "ശരിയാണ്", "ശരി അയച്ചോളൂ", "അയച്ചോളൂ", "ഉവ്വ്", "ഓക്കെ", "ayyicho", "sheri", "shari", "athe", "aanu", "ayakku", "cheytho"]
NO = ["no", "nope", "no thanks", "no don't send it", "don't send it", "do not send", "not yet", "never mind", "cancel", "cancel that", "stop",
      "that's wrong", "that is not right", "that's not correct", "not correct", "I don't want that", "no way",
      "വേണ്ട", "ഇല്ല", "അല്ല", "ശരിയല്ല", "അയയ്ക്കണ്ട", "venda", "alla", "illa", "vendaa"]
CHANGE = ["change it", "I want to change it", "I want to change something", "make a change", "make some changes", "edit it", "can I change it",
          "it needs a change", "change", "I need to change something", "let me change it", "something is wrong, change it",
          "മാറ്റണം", "മാറ്റം വേണം", "തിരുത്തണം", "ചേഞ്ച്", "maattanam", "maatanam", "thiruthanam", "thiruthu"]


# ---------------------------------------------------------------- the six situations
SITUATIONS = {
    "pension_stopped": ["my pension has stopped", "my pension stopped", "I have not got my pension for two months", "I haven't received my pension",
                        "no pension this month", "pension not received", "my pension is not coming", "my pension did not come for three months",
                        "pension nilachu", "pension kittunnilla", "enikku pension kittunnilla", "എന്റെ പെൻഷൻ കിട്ടുന്നില്ല", "പെൻഷൻ നിന്നുപോയി",
                        "പെൻഷൻ രണ്ട് മാസമായി കിട്ടിയിട്ടില്ല"],
    "mustering_due": ["I need to do mustering", "mustering is due", "I have to do my mustering", "life certificate mustering", "when is mustering",
                      "musteringinu povanam", "mustering cheyyanam", "മസ്റ്ററിംഗ് ചെയ്യണം", "മസ്റ്ററിംഗ് വേണം"],
    "doorstep_ended": ["doorstep delivery stopped", "home delivery ended", "my pension used to come to my house but not now",
                       "they stopped bringing my pension home", "veettil pension kondu varunnilla", "വീട്ടിൽ പെൻഷൻ കൊണ്ടുവരുന്നില്ല"],
    "document_due": ["I need to submit a document", "income certificate deadline", "I have to submit my income certificate", "document is due",
                     "certificate submit cheyyanam", "രേഖ സമർപ്പിക്കണം", "വരുമാന സർട്ടിഫിക്കറ്റ് കൊടുക്കണം"],
    "pension_check": ["has my pension come", "did my pension come", "is my pension paid", "check my pension", "pension vannoo", "pension vanno",
                      "പെൻഷൻ വന്നോ", "പെൻഷൻ വന്നോ എന്ന് നോക്കണം"],
    "complaint": ["I want to complain", "I want to make a complaint", "complaint about the panchayat office", "I have a complaint",
                  "paraathi kodukkanam", "paraathi und", "പരാതി നൽകണം", "പഞ്ചായത്തിൽ പരാതി ഉണ്ട്"],
}


# ---------------------------------------------------------------- HELD OUT: written separately, NOT used to tune the rules.
# These give the honest number. When one fails, fix the technique, then move it into the groups above and write a new unseen one.
HELD_CHANGE = [  # (text, x, y)
    ("could you make that Mary Joseph and not just Mary", "Mary", "Mary Joseph"),
    ("no, it's Mary Joseph not Mary", "Mary", "Mary Joseph"),
    ("the name should be Mary Joseph", "Mary", "Mary Joseph"),
    ("it should read Mary Joseph at the bottom", "Mary", "Mary Joseph"),
    ("instead of Mary, put Mary Joseph at the bottom of the letter", "Mary", "Mary Joseph"),
    ("use my full name Mary Joseph at the end", "Mary", "Mary Joseph"),
    ("swap Mary for Mary Joseph", "Mary", "Mary Joseph"),
    ("Mary Joseph, not Mary", "Mary", "Mary Joseph"),
    ("it's four months, not three months", "three months", "four months"),
    ("I'd rather have four months than three months", "three months", "four months"),
    ("make three months into four months", "three months", "four months"),
    ("the letter says three months but it has been four months", "three months", "four months"),
    ("Kunjamma is only half my mother's name, it should be Kunjamma Devi", "Kunjamma", "Kunjamma Devi"),
    ("I do not want Kunjamma, I want Kunjamma Devi", "Kunjamma", "Kunjamma Devi"),
    ("rather than Kunjamma please write Kunjamma Devi", "Kunjamma", "Kunjamma Devi"),
    ("can you put Kunjamma Devi where it says Kunjamma", "Kunjamma", "Kunjamma Devi"),
]
HELD_YES = ["yep that's it", "perfect", "go on", "okay good", "absolutely", "mm that's right", "yes yes", "sure thing", "that is fine", "good, send it"]
HELD_NO = ["nah", "not that", "no no no", "wrong", "that's not what I said", "negative", "absolutely not", "no I don't want it", "don't do that", "hold on, no"]
HELD_SITUATIONS = {
    "pension_stopped": ["my pension hasn't arrived this month", "pension is delayed", "no money in my account from the government",
                        "my widow pension is not credited", "my pension was not paid for the last two months", "the pension money stopped coming"],
    "mustering_due": ["do I need to do life verification", "Akshaya mustering", "mustering date", "I have to go for mustering"],
    "doorstep_ended": ["they used to deliver my pension at my door", "the society person stopped coming with my pension", "pension was brought to my house before"],
    "document_due": ["send in my income certificate by December", "paperwork deadline", "I must give a certificate to the panchayat"],
    "pension_check": ["did the money come in", "is the pension credited", "I want to see if my pension was paid", "pension status"],
    "complaint": ["the panchayat secretary is rude", "nobody listens at the office", "I want to complain about the clerk", "the officer behaved badly with me"],
}


# ---------------------------------------------------------------- UNSEEN (second round): written after the rules were tuned on everything above.
UNSEEN_CHANGE = [
    ("can you replace the name Mary with Mary Joseph at the end", "Mary", "Mary Joseph"),
    ("I think it should be Mary Joseph and not only Mary", "Mary", "Mary Joseph"),
    ("just Mary looks wrong, make it Mary Joseph", "Mary", "Mary Joseph"),
    ("please write four months in place of three months", "three months", "four months"),
    ("three months should be four months", "three months", "four months"),
    ("oh it's actually four months not three months", "three months", "four months"),
    ("I want Kunjamma Devi to appear instead of Kunjamma", "Kunjamma", "Kunjamma Devi"),
    ("kindly correct Kunjamma to Kunjamma Devi", "Kunjamma", "Kunjamma Devi"),
    ("Mary isn't enough, write Mary Joseph", "Mary", "Mary Joseph"),
    ("could we change late to delayed", "late", "delayed"),
    ("write delayed where it says late", "late", "delayed"),
    ("you wrote Thrissur but I meant Kozhikode", "Thrissur", "Kozhikode"),
    ("not Thrissur sorry, Kozhikode", "Thrissur", "Kozhikode"),
    ("put my full name, Mary Joseph, at the end", "", "Mary Joseph"),
    ("the signature needs my full name Mary Joseph", "", "Mary Joseph"),
]
UNSEEN_YES = ["yes of course", "yep go ahead", "sure why not", "uh huh", "that looks good", "all good", "fine by me", "exactly", "you got it", "yeah do that"]
UNSEEN_NO = ["no thanks", "not at all", "I changed my mind", "please don't", "not now", "nope not that", "that isn't right", "no that is wrong", "forget it", "absolutely not"]
UNSEEN_SITUATIONS = {
    "pension_stopped": ["I haven't been paid since September", "my old age pension has not come", "pension credit stopped two months ago", "they did not give me pension this month"],
    "mustering_due": ["my mustering is pending", "I have to prove I am alive for the pension", "Akshaya biometric for pension"],
    "doorstep_ended": ["pension used to be handed over at home by the society", "the home delivery of my pension ended"],
    "document_due": ["I must submit an income certificate", "they asked for a certificate before the last date"],
    "pension_check": ["has the pension been credited yet", "can you tell me if my pension is paid"],
    "complaint": ["I need to file a complaint", "the clerk refused to help me", "complaint against the village office"],
}


# ---------------------------------------------------------------- FRESH (third round): not tuned against. This is the fair estimate of how the rules do on new phrasings.
FRESH_CHANGE = [
    ("I'd like Mary Joseph rather than Mary", "Mary", "Mary Joseph"),
    ("replace Thrissur with Kozhikode please", "Thrissur", "Kozhikode"),
    ("it's wrong, three months is not right, it's four months", "three months", "four months"),
    ("the word late must be delayed", "late", "delayed"),
    ("make Kunjamma into Kunjamma Devi", "Kunjamma", "Kunjamma Devi"),
    ("Kunjamma Devi is correct, Kunjamma is not", "Kunjamma", "Kunjamma Devi"),
    ("please update the signature to Mary Joseph", "", "Mary Joseph"),
    ("I want my complete name Mary Joseph there", "Mary", "Mary Joseph"),
    ("change my name from Mary to Mary Joseph at the bottom", "Mary", "Mary Joseph"),
    ("Thrissur should be written as Kozhikode", "Thrissur", "Kozhikode"),
]
FRESH_YES = ["sounds fine", "I agree", "yes that is what I want", "correct, send", "yes thanks"]
FRESH_NO = ["no don't", "I disagree", "no that is not it", "wait no", "not really"]
FRESH_SITUATIONS = {
    "pension_stopped": ["my pension is missing this month", "I did not receive my widow pension", "no pension credited to my bank for two months"],
    "mustering_due": ["annual verification of pensioners", "do I have to go for the yearly mustering"],
    "doorstep_ended": ["now pension comes only to bank but earlier at home", "they ended home delivery of pension"],
    "document_due": ["income certificate submission last date", "which document do I have to submit for pension"],
    "pension_check": ["I want to know if the pension came", "any news whether my pension was credited"],
    "complaint": ["I am unhappy with the panchayat staff", "complaint about delay by the officer"],
}
