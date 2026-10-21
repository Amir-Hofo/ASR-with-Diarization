# ASR with Diarization (version 0.0.1)
commit: feat(asr): add base ASRModel inference class (v0.0.1)

## 🏗️ Major Changes
### 1. Build Base ASR Inference Pipeline
- **Model Initialization:** Created the base `ASRModel` class to load and manage speech recognition models via the `transformers` library (utilizing `AutoModelForCTC` and `AutoProcessor`).
- **Automated Preprocessing:** Implemented standard audio preprocessing using `torchaudio`, including automatic conversion of input files to mono and dynamic resampling to match the model's target sample rate.
- **Inference Method:** Developed the `transcribe` method for optimized model execution (`torch.no_grad()`) and decoding output tensors into the final transcribed text.