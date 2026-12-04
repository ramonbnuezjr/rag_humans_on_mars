"""Optional local Kokoro speech output, isolated from retrieval and generation."""

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import subprocess
import sys
import wave


SAMPLE_RATE = 24000
MAX_TEXT_CHARACTERS = 12000
_PIPELINES = {}


def _pipeline(lang_code):
    """Load Kokoro only when speech is explicitly enabled; cache per language."""
    if lang_code not in _PIPELINES:
        try:
            from kokoro import KPipeline
        except ImportError as error:
            raise RuntimeError(
                "Speech is optional. Install it with: python -m pip install -e '.[speech]'"
            ) from error
        _PIPELINES[lang_code] = KPipeline(lang_code=lang_code)
    return _PIPELINES[lang_code]


def speak_answer(text, output_path, *, enabled=False, voice="af_heart", play_audio=True):
    """Synthesize supplied answer text to a new WAV and optionally play it on macOS.

    The feature is off unless the caller opts in. Kokoro and its model are loaded
    lazily; first synthesis downloads model files and the selected voice from HF.
    The original text is sent to no remote inference service.
    """
    if not enabled:
        return None
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Provide non-empty answer text to speak.")
    if len(text) > MAX_TEXT_CHARACTERS:
        raise ValueError("Answer text exceeds the 12,000-character speech limit.")
    if not isinstance(voice, str) or not voice.startswith("af_"):
        raise ValueError("Choose a supported American English Kokoro voice (for example, af_heart).")

    destination = Path(output_path)
    if destination.suffix.lower() != ".wav":
        raise ValueError("Speech output path must end in .wav.")
    destination.parent.mkdir(parents=True, exist_ok=True)

    import numpy as np

    chunks = []
    for _graphemes, _phonemes, audio in _pipeline("a")(
            text.strip(), voice=voice, speed=1, split_pattern=r"\n+"):
        if audio is None:
            continue
        if hasattr(audio, "detach"):
            audio = audio.detach().cpu().numpy()
        chunk = np.asarray(audio, dtype=np.float32).reshape(-1)
        if chunk.size:
            chunks.append(chunk)
    if not chunks:
        raise RuntimeError("Kokoro returned no audio for this answer.")

    samples = np.clip(np.concatenate(chunks), -1.0, 1.0)
    pcm = (samples * 32767).astype("<i2").tobytes()
    descriptor = os.open(str(destination), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as file_obj:
            with wave.open(file_obj, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(SAMPLE_RATE)
                wav.writeframes(pcm)
    except Exception:
        destination.unlink(missing_ok=True)
        raise

    if play_audio:
        player = shutil.which("afplay")
        if not player:
            raise RuntimeError("WAV saved, but macOS afplay is unavailable; open the WAV manually.")
        subprocess.run([player, str(destination)], check=True)
    return destination


def main():
    parser = argparse.ArgumentParser(description="Speak answer text with local Kokoro and save a WAV.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--text", help="Answer text to speak")
    source.add_argument("--text-file", type=Path, help="UTF-8 text file containing an answer")
    parser.add_argument("--output", type=Path, help="New WAV path (default: audio/answer-<UTC timestamp>.wav)")
    parser.add_argument("--voice", default="af_heart", help="American English Kokoro voice (default: af_heart)")
    parser.add_argument("--no-play", action="store_true", help="Save the WAV without playing it")
    args = parser.parse_args()

    if args.text is not None:
        text = args.text
    elif args.text_file is not None:
        text = args.text_file.read_text(encoding="utf-8")
    else:
        text = sys.stdin.read()

    output = args.output or Path("audio") / (
        "answer-{}.wav".format(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")))
    try:
        saved = speak_answer(text, output, enabled=True, voice=args.voice, play_audio=not args.no_play)
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, "Speech failed: {}\n".format(error))
    print("Saved WAV: {}".format(saved))
    if not args.no_play:
        print("Played locally with afplay.")


if __name__ == "__main__":
    main()
