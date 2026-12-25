# DeepFake

Explainable multimodal deepfake analysis. A video is examined by separate face, face-over-time, voice and
lip-sync analyses; the findings are combined into `LIKELY_FAKE`, `LIKELY_REAL` or `UNCERTAIN`, and every
sentence of the explanation traces to a recorded measurement.

Project goals and design: [docs/README.md](docs/README.md). Decisions behind the current build:
[docs/final-plan.md](docs/final-plan.md). Measured performance: [docs/results.md](docs/results.md).

## Results in one table

Test split of FakeAVCeleb, identity-disjoint, for the models currently in use. Details and caveats:
[docs/results.md](docs/results.md).

| Analyses used | AUC | fakes flagged | genuine clips wrongly flagged |
|---|---|---|---|
| Face only | 0.815 | 67.4% | 5.4% |
| Face + face over time | 0.815 | 67.4% | 4.1% |
| Face + face over time + voice | 0.997 | 98.7% | 8.1% |

**On ordinary video it is far less reliable.** In a check on 10 YouTube clips, 4 of 5 deepfakes were flagged, but so
were 3 of 5 genuine clips ([details](docs/results.md#ordinary-video-10-youtube-clips)). Do not treat `LIKELY_FAKE`
on such video as evidence on its own.

The voice result does not carry over to other speech either: on 600 outside clips (the In-the-Wild set) the voice
model performed at chance, AUC 0.467 ([details](docs/results.md#voice-outside-speech-test-2026-12-05)). Even inside
FakeAVCeleb it is probably flattering: most of the dataset's synthetic voices carry digital silence or an unusually
quiet background that genuine clips rarely have.

Lip-sync is the pretrained Wav2Lip SyncNet. In the original evaluation it reached validation AUC 0.745, just under
the 0.75 bar to vote, so it is shown in reports but does not change the verdict.

## Setup

Needs Python 3.10 to 3.12 and ffmpeg on the PATH.

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -e ".[ml,api,dev]"
```

```powershell
.venv\Scripts\python -m pip install --no-deps facenet-pytorch
```

### Model files

Weights are not in git. Download the trained face and voice models from the GitHub release (about 126 MB):

```powershell
.venv\Scripts\python scripts\download_models.py
```

Then the lip-sync model (about 200 MB, needs git):

```powershell
.venv\Scripts\python scripts\setup_lipsync.py
```

All of these weights are for **research and non-commercial use only**: the face and voice models were trained on
FakeAVCeleb, and lip-sync is Wav2Lip's. A model that is missing is simply not run, and the report says so.

`configs/calibration.yaml` is bound to the exact weight files by their hashes. To train the face and voice models
again from the dataset `rashikasehgal/realitics-fakeavceleb-2000`:

1. Face models: save `nets.DeepfakeXception(pretrained=True).state_dict()` as `models/xception_ft.pt` (the ImageNet
   starting point), then call `train_visual.train(rows, models_dir, out_dir)` from `kaggle/train_visual.py` on a GPU.
   Copy its `xception_favc.pt` and `bilstm_favc.pt` to `models/xception_ft.pt` and `models/bilstm.pt`.
2. Voice model: run `kaggle/train_audio.py` and copy `audio_cnn_v4.pt` to `models/audio_cnn.pt`.
3. Run `kaggle/evaluate.py` with `DEEPFAKE_LIPSYNC=0` and use the `calibration.yaml` it writes.

`scripts/prepare_models.py` converts the original author's notebook exports, if you have them. It overwrites the
files above, and the calibration then no longer matches.

## Run

Dashboard on http://127.0.0.1:8000 (local use only; there is no authentication):

```powershell
.venv\Scripts\python -m deepfake.web
```

Command line (writes `report.json` and `report.html`):

```powershell
.venv\Scripts\python -m deepfake path\to\video.mp4 out
```

Tests:

```powershell
.venv\Scripts\python -m pytest
```

## How a verdict is reached

1. Each analysis produces a raw score, an input-quality reliability and timestamped measurements.
2. `configs/calibration.yaml`, fitted on the validation split, maps raw scores to calibrated ones and holds each
   analysis's thresholds. An analysis whose validation AUC is below 0.75 is shown but may not vote.
3. One reliable analysis above its threshold gives `LIKELY_FAKE`, and the report names it. Fakes often touch only
   one stream, so a genuine face does not cancel a synthetic voice.
4. `LIKELY_REAL` needs a usable face result and a usable voice result, none of them suspicious. The voice is usable
   only if the audio has at least 3 s; shorter audio is scored and shown but does not vote.
5. Everything else is `UNCERTAIN`. Without a calibration file every verdict is `UNCERTAIN`.

## Evaluation on Kaggle

Attach the dataset `rashikasehgal/realitics-fakeavceleb-2000` and a dataset holding the three converted
checkpoints (each may be split into `*.partNN`), enable GPU and internet, and run:

```python
!git clone -q https://github.com/PulkitTiwari87/Deep-Fake.git /kaggle/temp/deepfake
!python /kaggle/temp/deepfake/kaggle/evaluate.py
```

It checks that the splits are identity-disjoint, scores validation and test clips through the same code the
dashboard uses, fits calibration on validation, and writes `calibration.yaml` and `results.md`.

`kaggle/finish.py` continues from an earlier run's output (scores and retrained weights) and prints its results
to the log in stages, which survives a cancelled session.

## Limitations

- **Do not rely on the voice result outside FakeAVCeleb.** On outside speech it was at chance: a flag does not show
  that a voice is synthetic, and a pass does not show that it is genuine. `LIKELY_REAL` requires an unflagged voice
  result, so it is weaker there too. The model was also released with one agreed check not met (one noise-gated
  genuine clip is still flagged). See [docs/results.md](docs/results.md).
- **Audio shorter than 3 s gets no voice vote.** Its score follows length more than authenticity: in the outside
  test 76 of 83 genuine clips under 2 s were over the threshold. Such a video cannot be called `LIKELY_REAL`, and
  only the face analyses can call it `LIKELY_FAKE`.

- Scores are model outputs. They are not proof, and not the probability that a video was manipulated.
- Evaluation uses FakeAVCeleb clips, which are pre-cropped talking faces. Performance on full-frame, heavily
  compressed or unseen manipulation methods is not established.
- Only the primary face is analyzed. The face models read at most the first 600 frames.
- The voice analysis is meant to detect synthetic-speech traces. It does not identify the speaker.
- The face-over-time score combines appearance and change over time; there is no separate pure temporal model.

## Credits

Lip-sync uses
[Wav2Lip](https://github.com/Rudrabha/Wav2Lip) (K R Prajwal et al., ACM MM 2020). Face detection for the face
models uses [facenet-pytorch](https://github.com/timesler/facenet-pytorch).
