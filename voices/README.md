# Offline voices (Piper)

`ml_IN-meera-medium` (female) and `ml_IN-arjun-medium` (male) are Malayalam voices for [Piper](https://github.com/rhasspy/piper),
used only when no Sarvam key is set, so the app can still speak with no internet and no keys.

- Source: https://huggingface.co/rhasspy/piper-voices/tree/main/ml/ml_IN (the Piper voices repository is MIT-licensed)
- Both were fine-tuned on the Indic TTS Malayalam speech corpus; the model cards say "License: See URL" and point to
  https://www.kaggle.com/code/mpwolke/indic-tts-malayalam-speech-corpus. **The training-data licence has not been confirmed.**
  Check it before any commercial use; for the hackathon prototype they are used as an offline fallback only.
- 22.05 kHz, one speaker each, about 63 MB per voice.

## English voices

`en_US-amy-medium` (female) and `en_US-hfc_male-medium` (male) are used when the app language is English and the text is plain English
(Malayalam text always uses the Malayalam voices above). Source: https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US
(Piper voices repository MIT-licensed; check each voice's model card for its dataset licence before commercial use). About 63 MB each.

How they were chosen: ten Piper English voices were each asked to say the app's real sentences, then transcribed back with an
offline speech recogniser (PocketSphinx) and scored by word errors. Amy (female) and hfc_male were the clearest; the first male
choice (ryan) was clearly worse, and speaking too fast made words blur. The pace for each voice is `SLOWNESS_EN` in `backend/voice.py`
(>1 = slower). This is a proxy for a human ear, so listen and adjust.
