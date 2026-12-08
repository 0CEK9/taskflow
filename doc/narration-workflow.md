# AI narration workflow

## Recommendation

Kokoro-82M runs locally and creates separate audio clips for each slide. The expanded script contains 13,450 words across 48 slides. PowerPoint notes and the separate narration script are both generated from `doc/presentation-content.json`, so they stay synchronized. The final assembly has been rendered and checked with FFprobe; its measured duration is 126.90 minutes.

The selected voices are distinct American English presets: `af_heart` for slides 1–26 and `am_michael` for slides 27–48. Generate a short sample first, then review both voices before submission; change the voice flags and rerun if either is unsuitable. Do not clone either student's voice without explicit consent.

## Local setup

Use Python 3.11. The setup script installs Kokoro in `.run/kokoro-venv`. By default it selects the CUDA 13.2 PyTorch wheel for the local RTX 4060; use `-CpuOnly` on a machine without an NVIDIA GPU:

```powershell
powershell.exe -NoProfile -File tools/setup-kokoro.ps1
# CPU fallback:
powershell.exe -NoProfile -File tools/setup-kokoro.ps1 -CpuOnly
```

The first narration run downloads the model and voice assets. The generator disables Hugging Face's Xet transfer client by default because it stalled on this Windows network; the standard HTTPS downloader completed the model download. Generate two sample slides first:

```powershell
& .run/kokoro-venv/Scripts/python.exe tools/generate-narration.py --from-slide 1 --to-slide 1
& .run/kokoro-venv/Scripts/python.exe tools/generate-narration.py --from-slide 27 --to-slide 27
```

The generator writes one WAV and one cache metadata file per slide to `.run/narration/`, plus a resumable `manifest.json` with the voice, script hash, word count and measured audio duration. Rerunning skips a valid matching clip; if notes, voice, speed or the Kokoro package version changes, it regenerates only the affected clips. A partial run preserves valid cache entries for the other slides. At speed 1.2, the 48 WAVs measure about 91.26 minutes. The three assembled demo slots measure 35.35 minutes, with a small additional amount from slide tails. FFprobe measured the final MP4 at 7,614.23 seconds (2 hours, 6 minutes, 54 seconds; 126.90 minutes), within the 125–130 minute target. Four stale narration passages were corrected and only their audio segments regenerated. The build report is `.run/final/taskflow-presentation.build-report.json`. To generate all slides:

```powershell
& .run/kokoro-venv/Scripts/python.exe tools/generate-narration.py --voice-a af_heart --voice-b am_michael --split-slide 26 --speed 1.2
```

Review pronunciation and listen for artifacts in names, acronyms, HTTP verbs, code identifiers and dates. The generated voice is a draft; the presenters should verify claims and, if required by the instructor, replace the captured-screen walkthroughs with continuous live recordings. `.run/` is ignored by Git.

## Online alternative

Azure AI Speech is an account-based option. Microsoft's pricing page currently lists 500,000 characters per month of neural text-to-speech on its Free F0 tier. Check the region and current terms before using it. Edge TTS is a community Python wrapper around Edge's online speech service, rather than a documented Azure API, and may change or throttle.

## Video timing

Three narrated demo walkthroughs are assembled between sections, for about 35.35 minutes total. The first includes a 20.84-second Playwright browser capture of local CRUD actions. The cloud chapter includes 141.6 seconds of live direct-Supabase CRUD/RLS footage and 65.6 seconds of live Spring CRUD/persistence footage. The live Supabase two-user report passed 17/17 checks; the Spring health endpoint returned HTTP 200 with `UP`. Other demo time uses captured screens, test results and narration, so the complete 35.35 minutes is not continuous live screen recording. The exact recording plan is in `doc/demo-recording-script.md`. The build pipeline measures inputs and final MP4; it fails unless the final runtime is strictly more than 120 minutes and reports whether the 125–130-minute target was met. Missing demo videos are reported as missing inputs, never replaced with fabricated live results or empty holds.

## References

- [NVIDIA Kokoro inference package](https://github.com/NVIDIA/kokoro)
- [PyTorch Windows/CUDA installation](https://pytorch.org/get-started/locally/)
- [Azure AI Speech pricing](https://azure.microsoft.com/en-us/pricing/details/speech/)
- [Edge TTS package on PyPI](https://pypi.org/project/edge-tts/)
