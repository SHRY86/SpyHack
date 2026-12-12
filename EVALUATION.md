# Evaluation log

## Synthetic voice gate

Disabled. No independently labelled, consent-cleared genuine and synthetic calls were supplied for this application. Pretrained sound labels and English recognition are not voice authentication. Generated hum, tones or a handful of TTS examples would not establish detector error rates. No synthetic-voice score is shown.

| Condition | Genuine | Synthetic | False positive rate | False negative rate |
|---|---:|---:|---|---|
| Original | 0 | 0 | unmeasured | unmeasured |
| Compressed | 0 | 0 | unmeasured | unmeasured |
| Phone bandwidth | 0 | 0 | unmeasured | unmeasured |

Before enabling a licensed detector, freeze its revision and threshold on tuning speakers, hold out speakers and generators, keep derivatives in the same split, and measure per-condition errors and abstentions with confidence intervals. Include genuine phone paths separately from simulated filters.
