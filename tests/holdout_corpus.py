"""A FROZEN hold-out set: sentences written once, after the rules were tuned, and never used to tune them.

Why it exists: every sentence in tests/phrasing_corpus.py was added because the rules once misread it, so the rules now get all of them right
and the score there says nothing about NEW sentences. This file is the honest measure: the share of unseen sentences the keyword rules (no
language model) understand.

Rules for this file:
  * Do not edit the rules to make a sentence here pass. A miss is information, not a bug to patch for that sentence.
  * Do not add the misses to phrasing_corpus.py either; that would just hide them.
  * To measure again on genuinely new sentences, write a NEW file (holdout_2.py) and leave this one as it is.
Run:   python -m tests.test_holdout
"""

# situation -> sentences (English, Malayalam, and Malayalam typed in English letters)
SITUATIONS = {
    "pension_stopped": [
        "I haven't received my pension since last month", "my monthly pension stopped coming", "pension credit aayittilla",
        "എനിക്ക് രണ്ട് മാസമായി പെൻഷൻ കിട്ടുന്നില്ല", "the money from the government has not come into my bank for weeks",
        "അമ്മയുടെ പെൻഷൻ നിന്നുപോയി", "pension nintu poyi, enthu cheyyanam", "they stopped my widow pension suddenly"],
    "mustering_due": [
        "I have to go to the Akshaya centre for my fingerprint", "വർഷത്തിലൊരിക്കൽ ചെയ്യേണ്ട മസ്റ്ററിംഗ് ഇതുവരെ ചെയ്തില്ല",
        "when is the last date for mustering", "my father is bedridden, how can he do mustering at home", "musterring cheyyaan marannu poyi",
        "pension mustering ennu theerum", "ഫിംഗർപ്രിന്റ് വെരിഫിക്കേഷൻ ചെയ്യണം", "I missed the mustering deadline"],
    "doorstep_ended": [
        "the person who used to bring my pension home no longer comes", "pension veettil kondu varunnilla", "പെൻഷൻ ഇനി വീട്ടിൽ കൊണ്ടുവരില്ലേ",
        "is home delivery of pension discontinued", "now I have to go to the bank for my pension?",
        "my pension used to be delivered to my door, why did it end", "വീട്ടിൽ പെൻഷൻ എത്തിക്കുന്നത് നിർത്തി എന്ന് കേട്ടു", "no more doorstep pension?"],
    "document_due": [
        "I got a letter asking for my income certificate", "they want a new income certificate from me", "വരുമാന സർട്ടിഫിക്കറ്റ് ഹാജരാക്കണമെന്ന് പറഞ്ഞു",
        "where do I submit the certificate", "income certificate submit cheyyanam", "last date for submitting my documents",
        "I need to give papers to keep my pension", "സർട്ടിഫിക്കറ്റ് കൊടുക്കേണ്ട തീയതി ഓർമ്മിപ്പിക്കണം"],
    "pension_check": [
        "can you tell me whether my pension has been paid this month", "I want to check my pension status", "pension vannoo ennu ariyanam",
        "എന്റെ പെൻഷൻ വന്നോ", "is my name still on the pension list", "how do I check my pension on the website",
        "പെൻഷൻ സ്റ്റാറ്റസ് എങ്ങനെ നോക്കാം", "check if pension credited"],
    "complaint": [
        "the secretary is not answering my application", "I applied three months ago and nothing happened",
        "അപേക്ഷയിൽ ഒരു നടപടിയും ഉണ്ടായില്ല, പരാതി നൽകണം", "I want to file a grievance against the office", "panchayath officer enne avagananichu, parathi kodukkanam",
        "my application was rejected without a reason", "പെൻഷൻ അപേക്ഷ തള്ളിക്കളഞ്ഞു, പരാതിപ്പെടണം", "nobody is helping me at the ward office"],
}

YES = ["yes that is correct", "ശരിയാണ്", "athe", "aanu sheriyaanu", "okay send", "right, go ahead", "അതെ അതുതന്നെ", "yes please do"]
NO = ["no that's wrong", "അല്ല", "venda", "illa", "don't send it yet", "that is not right", "വേണ്ട അയക്കണ്ട", "no, wait"]
CHANGE = ["I want to change something", "let me edit it", "എനിക്ക് മാറ്റം വരുത്തണം", "maattam venam", "can I fix one thing", "one correction please",
          "തിരുത്തണം", "wait I need to correct that"]

# (sentence, old value, new value); old value "" means "the name at the end"
CHANGES = [
    ("please make Mary into Mary Joseph", "Mary", "Mary Joseph"), ("it should read Mary Joseph and not Mary", "Mary", "Mary Joseph"),
    ("swap three months for four months", "three months", "four months"), ("Thrissur is wrong, write Kozhikode", "Thrissur", "Kozhikode"),
    ("replace the word late with delayed", "late", "delayed"), ("can you put Kunjamma Devi where it says Kunjamma", "Kunjamma", "Kunjamma Devi"),
    ("മേരി എന്നത് മേരി ജോസഫ് എന്നാക്കൂ", "മേരി", "മേരി ജോസഫ്"), ("Kunjamma maatti Kunjamma Devi aakkoo", "Kunjamma", "Kunjamma Devi"),
    ("it's four months, not three months", "three months", "four months"), ("the name at the end should be Mary Joseph", "", "Mary Joseph"),
    ("I'd like Kozhikode here, not Thrissur", "Thrissur", "Kozhikode"), ("make my name Mary Joseph at the bottom", "", "Mary Joseph"),
]
