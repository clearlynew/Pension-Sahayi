# Native-speaker review guide: regional Malayalam phrases

Thank you for helping. Pension Sahayi is used by elderly people in Malabar, Kochi/central Kerala and Travancore. They do not speak textbook
Malayalam, and a voice assistant that only understands formal words will fail them. This is how you teach it how real people talk.

## What you will do (about 30-60 minutes)

1. Open **`phrasebook_template.csv`** in Google Sheets or Excel (choose UTF-8 if asked; Malayalam must display correctly).
2. The first 37 rows are what the app **already understands** (standard Malayalam). Read them: they show the kind of phrase we want.
3. The rows below them are **blank, one block per region** (malabar, kochi, travancore) and **per situation**. Each row has a question in the
   `prompt` column, for example: *How would someone from MALABAR say: "my pension has stopped / is not coming"?*
4. Fill in what an ordinary older person from that region would **actually say**:
   - `phrase_ml`: the phrase in **Malayalam script**, short and natural (2-5 words), the way it is spoken, not formal or bookish.
   - `typed_form`: how people type it in English letters ("Manglish"), if you know a common spelling.
   - `example_sentence`: optional, a full sentence using it.
   - `native_speaker_verified`: write **yes** only if you are sure this is natural speech for that region. Leave it blank or write **no** if unsure.
   - `notes`: anything useful ("mostly older people", "also used in Kochi").
5. Add **more rows** (copy a row, change the phrase) whenever you can think of another way to say it. More variety is better.
6. Send the file back. Do not rename the columns.

## What to include

- **Yes / no / change / keep / back / cancel:** the short answers people give to "Is that right?" ("ഉവ്വ്", "അതെ", "ആ", "ഓ"...). Regions differ a lot here.
- **The six situations:** pension stopped, mustering due, home delivery ended, a document due, "has my pension come?", complaint.
  Include the colloquial verb forms and contractions (how "കിട്ടിയില്ല" sounds in your region, for example), and common mixed English words
  ("pension", "certificate", "office", "bank").
- Words people use for **money / pension** in your area, and for **the office** ("പഞ്ചായത്ത്", "വില്ലേജ്", "അക്ഷയ").

## What to avoid

- Formal written Malayalam that nobody says aloud.
- Very short fragments that could mean different things (a single letter or a common word like "ആ" alone for a *situation*). It is fine for yes/no.
- Phrases you are not sure about: leave `native_speaker_verified` empty. They are saved as drafts and stay **inactive**.

## How your answers are used (and cannot cause harm)

- Rows marked `yes` become **verified** and are then used in two ways: the keyword rules (so it works with no AI key) and as examples
  shown to the language model (so it understands more when a key is set).
- Anything not marked `yes` is stored but **never used**. A wrong or unsure phrase cannot affect the app.
- Even when a phrase is used, the app **always reads back what it understood** and waits for a yes before doing anything, so a wrong
  match is caught by the person.

## For whoever receives the file (developer steps, in this order)

```bash
python -m backend.phrasebook eval filled_phrasebook.csv --no-model   # 1. BEFORE importing: how much of their language does the app already understand?
python -m backend.phrasebook eval filled_phrasebook.csv              # 2. same, plus your language model if a key is set in .env (compare the columns)
python -m backend.phrasebook import filled_phrasebook.csv            # 3. merge; prints problems per row
python -m backend.phrasebook check                                   # 4. every verified phrase must be understood by the rules
pytest -q                                                            # 5. regression tests
```

Steps 1-2 give the real coverage numbers (by meaning and by region) and list the phrases neither the rules nor the model understood: those
are what the import in step 3 fixes. Quote the numbers from step 1 and 2, then re-run step 1 after the import to show the improvement.
`check` also reports any two phrases of different meanings that overlap (a likely mix-up); fix those before shipping.
