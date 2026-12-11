# Rehearse with a real microphone path

`rehearse.py` records one projector in real time while Chromium feeds a WAV through the microphone path at normal speed: OpenAI Realtime transcribes it (this spends OpenAI credit) and the streaming author draws. Run it from `slides/tom`, one take at a time, each into a new folder:

```sh
.venv/bin/python -Bu Lab/rehearse.py TALK.wav takes/NAME 8950
.venv/bin/python -Bu Lab/rehearse.py TALK.wav takes/NAME 8950 --refs /path/to/slides
```

The first is blind; the second gives Tom the speaker's own pages. `--start 25 --duration 70` chooses a passage in seconds, `--tail 8` leaves time for unfinished marks, `--opening-look chalk` sets the first surface, `--brief "This is a formal seminar"` adds a private note, `--model gpt-6.2-astra` changes the author, and `--no-search` keeps a confidential subject off public look-ups. The recording is 1600 by 900 at 24 frames a second, with `clocks.json` holding the browser and pen timestamps. Keep the MP4, audio, transcript and logs private.

For a take that costs no transcription, `tools/sample.sh NAME PORT` with `TOM=1` plays a recording's timed words into the same author instead (see the main guide).
