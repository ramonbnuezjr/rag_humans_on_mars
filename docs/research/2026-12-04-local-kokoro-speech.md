# Optional local Kokoro speech

Date: 2026-12-04

## Outcome

An optional standalone speech module now accepts answer text, synthesizes it with Kokoro on the local Mac, saves a WAV, and can play that WAV with macOS `afplay`. The code is isolated in `src/mars_rag/speech.py`; installing the speech dependencies is optional and retrieval does not load the module. The CLI is `mars-rag-speak`, registered by the project package configuration.

The demonstrated sample is `audio/food-water-answer.wav`. It contains 17.425 seconds of mono, 24 kHz, signed 16-bit PCM audio. The command completed successfully, saved the file, and played it locally. `audio/` is ignored by Git, so generated audio and user questions are not added to the repository by this feature.

## Usage

Install the optional extra:

```sh
.venv/bin/python -m pip install -e '.[speech]'
```

Speak supplied text, save a new WAV under `audio/`, and play it:

```sh
.venv/bin/mars-rag-speak --text "Text to read aloud."
```

Choose an output path with `--output audio/my-answer.wav`, or add `--no-play` to save without playback. The CLI also accepts `--text-file` or standard input. Existing output files are not overwritten. The module API defaults to disabled (`enabled=False`); callers must explicitly enable it. Inference is local and the text is not sent to a remote inference service.

## Downloads and dependency boundary

The project pins the optional PyPI dependency `kokoro==0.9.4` in the `speech` extra. The package pulls Kokoro and its runtime dependencies only when that extra is installed. On first synthesis, Kokoro downloads model and voice assets from Hugging Face; the text frontend also needs spaCy's `en_core_web_sm` model, which this machine downloaded from the spaCy GitHub release. Those assets are then used locally. The Kokoro-82M model card identifies the weights as Apache-2.0 licensed. This implementation does not select an answer-generation provider or transfer question/document text to one.

Sources: [Kokoro official repository and usage](https://github.com/hexgrad/kokoro), [Kokoro-82M model card](https://huggingface.co/hexgrad/Kokoro-82M), and [Kokoro package release on PyPI](https://pypi.org/project/kokoro/).

The package includes a sizeable machine-learning stack, including PyTorch. The dependency/version choice is explicit and optional; no vulnerability scan or independent package provenance audit was run for this addition. The project retains its existing Python baseline.

## Boundary and next step

The current application performs evidence retrieval and shows passages; it does not generate an answer or hold a generated-answer object. Therefore, this module currently speaks text supplied through its CLI/API and is **not** called automatically after an answer, and no voice control appears in the web UI. Connecting it to future answer generation should happen only after that generation step and its provider/data-transfer boundary are selected. Keep TTS as a separate optional stage, and let the caller decide whether speech is enabled.

## Verification

- Installed the optional extra in the ignored project virtual environment.
- Ran the CLI on a previously written food-and-water answer; it downloaded missing model assets, generated the WAV, and completed macOS playback.
- Confirmed the output format and duration with macOS audio metadata tools.
- Did not run the software test suite for this change.
