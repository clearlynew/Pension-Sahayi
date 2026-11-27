"""Keyless (no AI key) understanding of free-form sentences: Malayalam, English and typed Malayalam ("Manglish").
Two sets: the first was used to tune the keyword rules; the second was written afterwards, as an honest check on unseen sentences."""
import re

import pytest

from backend import llm


@pytest.fixture(autouse=True)
def keyless(monkeypatch):
    for k in ("SARVAM_API_KEY", "GROQ_API_KEY", "ANTHROPIC_API_KEY", "BEDROCK_MODEL_ID", "AWS_BEARER_TOKEN_BEDROCK", "LLM_PROVIDER"):
        monkeypatch.delenv(k, raising=False)
    assert llm.provider() is None


TUNED = [("എന്റെ പെൻഷൻ നിന്നുപോയി","pension_stopped"),("പെൻഷൻ കിട്ടുന്നില്ല","pension_stopped"),("രണ്ട് മാസമായി പെൻഷൻ വന്നിട്ടില്ല","pension_stopped"),
("ക്ഷേമ പെൻഷൻ മുടങ്ങി","pension_stopped"),("my pension has stopped","pension_stopped"),("I am not getting my pension since September","pension_stopped"),
("pension kittunnilla","pension_stopped"),("ente pension nilachu","pension_stopped"),("pension mudangi","pension_stopped"),("amma ku pension kittunilla","pension_stopped"),
("pension kittiyilla","pension_stopped"),("pension vannilla","pension_stopped"),("2 masamayi pension illa","pension_stopped"),
("മസ്റ്ററിംഗ് ചെയ്യണം","mustering_due"),("mustering cheyyanam","mustering_due"),("I need to do mustering","mustering_due"),("അക്ഷയയിൽ പോകണം മസ്റ്ററിംഗിന്","mustering_due"),("life certificate mustering notice vannu","mustering_due"),
("വീട്ടിൽ വന്ന് പെൻഷൻ തരുന്നത് നിർത്തി","doorstep_ended"),("doorstep delivery stopped","doorstep_ended"),("പെൻഷൻ വീട്ടിൽ എത്തിക്കുന്നത് ഇല്ലാതായി","doorstep_ended"),("home delivery of pension has ended","doorstep_ended"),
("വരുമാന സർട്ടിഫിക്കറ്റ് കൊടുക്കണം","document_due"),("I have to submit a document by next week","document_due"),("certificate submit cheyyanam deadline undu","document_due"),("ലൈഫ് സർട്ടിഫിക്കറ്റ് സമർപ്പിക്കണം","document_due"),
("പെൻഷൻ വന്നോ?","pension_check"),("has my pension come?","pension_check"),("pension vannoo","pension_check"),("ഈ മാസത്തെ പെൻഷൻ കിട്ടിയോ","pension_check"),("did my pension arrive this month","pension_check"),("pension kittiyo","pension_check"),
("പഞ്ചായത്ത് ഓഫീസിനെതിരെ പരാതി","complaint"),("I want to complain about the office","complaint"),("panchayat office il parathi","complaint"),("ഉദ്യോഗസ്ഥർ മറുപടി തരുന്നില്ല","complaint"),("nobody replies at the municipality","complaint"),
("hello","none"),("have you eaten?","none"),("what is the weather","none"),("ഇന്ന് മഴ പെയ്യുമോ","none"),("tell me a joke","none"),("my name is Suresh","none"),("thank you","none"),("yes","none"),("ശരി","none")]

UNSEEN = [("മൂന്ന് മാസമായി എന്റെ വിധവ പെൻഷൻ ലഭിച്ചിട്ടില്ല","pension_stopped"),("അച്ഛന്റെ പെൻഷൻ ബാങ്കിൽ വരുന്നില്ല","pension_stopped"),("ente achante pension varunnilla","pension_stopped"),
("my mother's disability pension stopped last month","pension_stopped"),("pension nilakkuka aayirunnu, ippo illa","pension_stopped"),("fisheries pension has not been credited for two months","pension_stopped"),
("മസ്റ്ററിംഗ് ചെയ്തില്ലെങ്കിൽ പെൻഷൻ പോകുമോ","mustering_due"),("when is the mustering deadline","mustering_due"),("akshaya centre il mustering cheyyan pokanam","mustering_due"),
("അമ്മയ്ക്ക് അക്ഷയ കേന്ദ്രത്തിൽ പോകാൻ പറ്റില്ല, മസ്റ്ററിംഗ് വേണം","mustering_due"),
("സഹകരണ ബാങ്കിൽ നിന്ന് വീട്ടിൽ പണം കൊണ്ടുവരുന്നത് നിന്നു","doorstep_ended"),("the cooperative society man no longer brings the pension to our house","doorstep_ended"),("ഇനി വീട്ടിൽ പെൻഷൻ കിട്ടില്ലെന്ന് പറഞ്ഞു","doorstep_ended"),
("എനിക്ക് വരുമാന സർട്ടിഫിക്കറ്റ് ഓഫീസിൽ കൊടുക്കണം","document_due"),("they asked me to submit my ration card copy","document_due"),("aadhaar link certificate submit cheyyaan paranju","document_due"),
("ഈ മാസത്തെ പെൻഷൻ അക്കൗണ്ടിൽ വന്നോ എന്ന് അറിയണം","pension_check"),("check if my pension was credited","pension_check"),("ente pension account il vannoo","pension_check"),("പെൻഷൻ ഇന്നലെ കിട്ടിയോ എന്ന് നോക്കാമോ","pension_check"),
("പഞ്ചായത്തിലെ ക്ലാർക്ക് മോശമായി പെരുമാറി","complaint"),("I want to file a complaint against the secretary","complaint"),("municipality il ninnu oru reply um kittunnilla, parathi kodukkanam","complaint"),
("ഓഫീസിൽ പോയിട്ട് ആരും ശ്രദ്ധിക്കുന്നില്ല","complaint"),
("good morning","none"),("who made you","none"),("ഇന്ന് എന്ത് ഉച്ചഭക്ഷണം","none"),("how are you","none"),("help","none"),("മകൻ ഗൾഫിലാണ്","none"),("my name is Lakshmi","none"),("ok","none")]


def _run(cases):
    right, wrong, unsure = 0, [], []
    for text, expected in cases:
        r = llm.rule_classify(text)
        sure = r["confidence"] >= 0.75 and not r["unclear"]
        got = r["case_type"] if sure else "none"
        if got == expected:
            right += 1
        elif sure and got != "none":
            wrong.append((text, expected, got))        # confidently wrong: the worst outcome (the person can still correct the chip)
        else:
            unsure.append(text)                        # not sure: the app asks "Is this about X?" or shows the six cards
    return right, wrong, unsure


def test_tuned_sentences_are_all_right():
    right, wrong, unsure = _run(TUNED)
    assert not wrong and not unsure and right == len(TUNED)


def test_unseen_sentences_are_mostly_right_and_never_confidently_wrong():
    right, wrong, unsure = _run(UNSEEN)
    assert wrong == []
    assert right / len(UNSEEN) >= 0.9, (right, len(UNSEEN), unsure)


def test_chit_chat_never_becomes_a_pension_case():
    for text in ("hello", "good morning", "how are you", "tell me a joke", "have you eaten?", "ശരി", "yes", "thank you", "ok"):
        r = llm.rule_classify(text)
        assert r["unclear"] or r["case_type"] == "unsupported", text
