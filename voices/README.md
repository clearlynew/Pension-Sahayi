# Offline voices (Piper)

The `.onnx` model files (about 240 MB) are not stored in git. `python scripts/fetch_voices.py` downloads them here and checks each one
against a fixed SHA-256; the Docker build and CI run it for you. The small `.onnx.json` settings files stay in git.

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

## Licences: read before any commercial use

Checked against each voice's model card (https://huggingface.co/rhasspy/piper-voices). This is a reading of public text, not legal advice.

| Voice | Dataset and licence on its model card | Trained from |
|---|---|---|
| `ml_IN-meera-medium`, `ml_IN-arjun-medium` | Indic TTS Malayalam corpus, licence "See URL", not confirmed | fine-tuned from the English **lessac** voice |
| `en_US-hfc_male-medium` | Hi-Fi Captain, **CC BY-NC-SA 4.0 (non-commercial)** | fine-tuned from **lessac** |
| `en_US-amy-medium` | Mycroft Mimic3 voices, licence "See URL" | fine-tuned from the Hi-Fi TTS voice (CC BY 4.0, LibriVox recordings) |

The **lessac** voice comes from the Blizzard 2013 data, whose licence limits the "Materials" to research purposes and excludes commercial use,
including voice-synthesis products. Three of our four voices are fine-tuned from it, so they should be treated as **research and prototype only**.
Models trained only on LibriTTS (CC BY 4.0, public-domain LibriVox recordings) would allow commercial use with attribution, but none of the
voices above is one of those.

What this means here: the Piper voices are only the offline fallback. In a real launch they are replaced by Sarvam's licensed voice
(or by CC BY voices such as a LibriTTS-trained Piper voice for English). Nothing in the app depends on them.
