"""A SECOND frozen test set (9 Dec 2026), written to compare the keyword rules, a small local model and Nova Pro on sentences none of
them were tuned on. Mostly Malayalam script and Manglish, the way people actually speak (no punctuation, everyday words, indirect
phrasing), plus off-topic sentences the app should NOT treat as a pension problem.

Rules for this file (as for holdout_corpus.py):
  * Freeze it once checked by a native speaker. After that, never edit it to make a model or the rules look better.
  * Do not tune the rules or pick model examples from it. A miss is information.
"""

# situation -> sentences
SITUATIONS = {
    "pension_stopped": [
        "ഈ മാസത്തെ പൈസ ഇതുവരെ വന്നിട്ടില്ല മോനേ",
        "ക്ഷേമ പെൻഷൻ മൂന്നു മാസമായി മുടങ്ങിക്കിടക്കുവാ",
        "വാർധക്യ പെൻഷൻ ബാങ്കിൽ വരുന്നില്ല",
        "അച്ഛന്റെ പെൻഷൻ പെട്ടെന്ന് നിന്നു, ആരും ഒന്നും പറഞ്ഞില്ല",
        "ഓണത്തിനു ശേഷം ഒരു രൂപ പോലും കിട്ടിയിട്ടില്ല",
        "ബാങ്കിൽ ചെന്നപ്പോൾ പെൻഷൻ തുക വന്നിട്ടില്ല എന്ന് പറഞ്ഞു",
        "vidhava pension kittunnilla randu maasamaayi",
        "ente pension cash account il varunnilla",
        "kshema pension mudangi",
        "ammaykku kittikondirunna pension ippo illa",
        "my mother's old age pension has not been credited since September",
        "disability pension stopped after I changed my bank",
    ],
    "mustering_due": [
        "അക്ഷയയിൽ പോയി വിരലടയാളം കൊടുക്കണോ",
        "മസ്റ്ററിങ് ചെയ്യാൻ ഇനി എത്ര ദിവസം ഉണ്ട്",
        "കിടപ്പിലായ അമ്മയുടെ മസ്റ്ററിങ് വീട്ടിൽ വന്ന് ചെയ്യുമോ",
        "വിരൽ പതിയുന്നില്ല, മസ്റ്ററിങ് നടന്നില്ല",
        "ഈ വർഷത്തെ മസ്റ്ററിങ് കഴിഞ്ഞോ എന്ന് അറിയില്ല",
        "ജീവിച്ചിരിക്കുന്നു എന്ന് തെളിയിക്കാൻ എവിടെ പോകണം",
        "akshaya il poyi viral pathikkanam ennu paranju",
        "mastering date kazhinjo",
        "biometric cheyyan pattiyilla vayassayathu kondu",
        "aadhaar vechu mustering cheyyanam ennu ward member paranju",
        "do I need to give my thumb impression again this year",
        "my grandmother's fingerprints don't scan, what now",
    ],
    "doorstep_ended": [
        "സഹകരണ ബാങ്കിലെ ആൾ ഇപ്പോൾ പൈസയുമായി വീട്ടിൽ വരുന്നില്ല",
        "പെൻഷൻ ഇനി വീട്ടിൽ കിട്ടില്ലേ",
        "നടക്കാൻ വയ്യ, ബാങ്കിൽ പോയി പെൻഷൻ വാങ്ങാൻ പറ്റില്ല",
        "വീട്ടിലെത്തിച്ചു തന്നിരുന്ന പെൻഷൻ നിർത്തിയോ",
        "ഇനി മുതൽ പെൻഷൻ അക്കൗണ്ടിലേക്ക് മാത്രമേ വരൂ എന്ന് കേട്ടു",
        "മുമ്പ് ഒരാൾ പെൻഷൻ കൊണ്ടുവന്നു തരുമായിരുന്നു, ഇപ്പോൾ ആരും വരുന്നില്ല",
        "bank il ninnu aal veettil varunnilla pension tharaan",
        "ini pension vangan bank il thanne pokano",
        "society kaaran ippo cash kondu varunnilla",
        "veettil kondu tharunna pension nirthi",
        "the cooperative bank agent stopped bringing cash to our house",
        "my father can't walk to the bank, will they still deliver his pension",
    ],
    "document_due": [
        "വില്ലേജ് ഓഫീസിൽ നിന്ന് വരുമാന സർട്ടിഫിക്കറ്റ് വാങ്ങി എവിടെ കൊടുക്കണം",
        "പഞ്ചായത്തിൽ നിന്ന് കത്ത് വന്നു, രേഖകൾ കൊടുക്കണമെന്ന്",
        "പുനർവിവാഹം ചെയ്തിട്ടില്ല എന്ന സാക്ഷ്യപത്രം ചോദിച്ചു",
        "ആധാർ കോപ്പി കൊടുക്കാൻ എത്ര ദിവസം ഉണ്ട്",
        "രേഖകൾ സമർപ്പിക്കാനുള്ള അവസാന തീയതി എന്നാണ്",
        "വരുമാനം തെളിയിക്കുന്ന കടലാസ് വേണമെന്ന് പഞ്ചായത്തിൽ പറഞ്ഞു",
        "varumana certificate kodukkanam ennu paranju",
        "panchayath il ninnu oru notice vannu, papers kodukkanam",
        "remarriage illa ennu certificate venam ennu",
        "income certificate edukkaan marannu, ini enthu",
        "the panchayat sent a notice asking for proof of income",
        "they asked my aunt for a non-remarriage certificate by the end of the month",
    ],
    "pension_check": [
        "ഈ മാസത്തെ പെൻഷൻ അക്കൗണ്ടിൽ കേറിയോ എന്ന് നോക്കാമോ",
        "എന്റെ പേര് ഇപ്പോഴും ലിസ്റ്റിൽ ഉണ്ടോ",
        "സേവന പെൻഷൻ സൈറ്റിൽ എന്റെ വിവരം എങ്ങനെ കാണാം",
        "പെൻഷൻ അനുവദിച്ചോ എന്ന് അറിയണം",
        "എന്റെ പെൻഷൻ അപേക്ഷയുടെ സ്ഥിതി എന്താണ്",
        "ഈ തവണ പെൻഷൻ വന്നോ എന്ന് ഒന്ന് പറയാമോ",
        "pension vanno ennu onnu nokkamo",
        "ee maasam pension credit aayo",
        "ente pension status onnu parayamo",
        "list il ente peru undo ennu ariyanam",
        "has this month's welfare pension been paid yet",
        "how can I see my pension details online",
    ],
    "complaint": [
        "വില്ലേജ് ഓഫീസർ എന്റെ അപേക്ഷ മാസങ്ങളായി തീർപ്പാക്കുന്നില്ല",
        "ഓഫീസിൽ ചെന്നപ്പോൾ മോശമായി പെരുമാറി",
        "കൈക്കൂലി ചോദിച്ചു, എവിടെ പരാതിപ്പെടണം",
        "പലതവണ പോയിട്ടും ആരും സഹായിക്കുന്നില്ല",
        "എന്റെ അപേക്ഷ കാരണം പറയാതെ നിരസിച്ചു",
        "മുഖ്യമന്ത്രിക്ക് പരാതി കൊടുക്കണം",
        "office il chennappol avar enne thirichu ayachu, onnum cheythilla",
        "parathi kodukkanam, aarum kelkunnilla",
        "application kodutittu aaru maasam aayi, oru vivaravum illa",
        "kaikkooli chodichu",
        "the clerk keeps asking me to come back next week",
        "I want to complain about how the welfare officer treated my mother",
    ],
}

# Not a welfare-pension problem: the app should say it cannot help with this (case_type "unsupported").
# Some share words with pension problems on purpose (bank, card, Aadhaar, fund, bill).
OFF_TOPIC = [
    "റേഷൻ കാർഡിൽ പേര് ചേർക്കണം",
    "കറന്റ് ബില്ല് എങ്ങനെ അടയ്ക്കാം",
    "എന്റെ ക്രെഡിറ്റ് കാർഡ് ബില്ല് കൂടുതലാണ്",
    "ബസ് കൺസഷൻ കാർഡ് കിട്ടാൻ എന്ത് ചെയ്യണം",
    "മകന് സ്കോളർഷിപ്പിന് അപേക്ഷിക്കണം",
    "വീടിന്റെ കരം അടയ്ക്കണം",
    "എന്റെ മൊബൈൽ റീചാർജ് ചെയ്യണം",
    "ration kada eppol thurakkum",
    "kseb bill kooduthal aanu",
    "doctor appointment edukkanam",
    "bank loan EMI adaykkan marannu",
    "aadhaar card il address maattanam",
    "life insurance policy claim cheyyanam",
    "what's the weather in Kochi today",
    "how do I get a new gas connection",
    "I want to renew my driving licence",
    "can you book a train ticket to Chennai",
    "my provident fund withdrawal is pending",
]
