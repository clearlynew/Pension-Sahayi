"""Tuning set for keyword normalisation (backend/kwnorm.py), written 8 Dec 2026, separate from the frozen hold-out.

Typed Malayalam ("Manglish") spelled the many ways people type it, English words that speech-to-text writes in Malayalam script,
the "X aayilla" (X has not happened) shape, and Malayalam words with endings attached. The rules MAY be tuned to these sentences;
the hold-out (tests/holdout_corpus.py) is scored once afterwards and never tuned to.

    python -m tests.tuning_report      # score with and without normalisation, and every miss"""

SITUATIONS = {
    "pension_stopped": [
        "pension kittunnilla",
        "pension kitunila ippo",
        "ente pension kittiyittu randu maasamayi",            # (it has been two months since I got it) is ambiguous on its own: kept as a hard case
        "pension nilachu poyi",
        "pension mudangiyittu moonnu maasam",
        "penshan vannittilla",
        "pension amount account il vannilla",
        "pension deposit aayilla",
        "pension paid aayittilla ithuvare",
        "pension transfer cheythittilla",
        "പെൻഷൻ ക്രെഡിറ്റ് ആയിട്ടില്ല",
        "പെൻഷൻ ഡെപ്പോസിറ്റായില്ല",
        "പെൻഷൻ അക്കൗണ്ടിൽ വന്നിട്ടില്ല",
        "അമ്മയുടെ പെൻഷൻ നിന്നുപോയി",
        "പെൻഷൻ കിട്ടാതായി",
        "kazhinja masam muthal pension illa",
        "pension sasped cheythu",
        "pension suspend aayi",
    ],
    "mustering_due": [
        "mastaring cheyyanam",
        "musttering cheyyan undu",
        "masteringinu enthu venam",
        "ബയോമെട്രിക് വെരിഫിക്കേഷൻ ചെയ്യാനുണ്ട്",
        "ലൈഫ് സർട്ടിഫിക്കറ്റ് കൊടുക്കണം",
        "viral adayalam pathikkanam",
        "വിരലടയാളം പതിപ്പിക്കണം",
        "jeevan pramaan venam",
    ],
    "doorstep_ended": [
        "pension veettil ethikkunnilla",
        "veettil kondu tharunnilla ippo",
        "ഹോം ഡെലിവറി നിർത്തി",
        "ഡോർ സ്റ്റെപ്പ് ഡെലിവറി ഇല്ല",
        "ippo pension vangan bankil pokanam",
        "society kaaran ippo varunnilla",
    ],
    "document_due": [
        "varumana sarttifikket kodukkanam",
        "income certificate submit cheyyanam",
        "ഇൻകം സർട്ടിഫിക്കറ്റ് സബ്മിറ്റ് ചെയ്യണം",
        "ഡോക്യുമെന്റ് കൊടുക്കാനുള്ള ലാസ്റ്റ് ഡേറ്റ്",
        "rekhakal samarppikkanam",
    ],
    "pension_check": [
        "pension vanno",
        "pension vannoo ennu ariyanam",
        "ee masathe pension kittiyo",
        "pension credit aayo",
        "പെൻഷൻ ക്രെഡിറ്റായോ",
        "pension status nokkanam",
        "ente peru listil undo",
    ],
    "complaint": [
        "panchayath officil parathi kodukkanam",
        "secretary marupadi tharunnilla",
        "officer moshamayi perumari",
        "aarum shraddhikkunnilla",
        "apeksha thalli",
        "എന്റെ അപേക്ഷ റിജക്ട് ചെയ്തു",
        "ക്ലർക്ക് റൂഡ് ആയി സംസാരിച്ചു",
        "ഓഫീസിൽ കംപ്ലൈന്റ് കൊടുക്കണം",
    ],
}

# sentences that must NOT become a pension situation (normalisation must not invent one)
UNSUPPORTED = [
    "ente peru mary",
    "njan sukhamayirikkunnu",
    "innu mazha undu",
    "ഇന്ന് ചായ കുടിച്ചു",
    "credit card bill",
    "my grandson is visiting",
]
