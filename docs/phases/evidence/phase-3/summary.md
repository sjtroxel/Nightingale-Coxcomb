# Phase 3: the official results

N = 959 judgments; the floor (constant per type) 624 of 959 = 65.1%

| Arm | Accuracy over N (%) | 95% interval | Count | Cut off (%) | $ per 1,000 (Batch) | Time |
|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 74.0 | 69.1 to 78.6 | 710 of 959 | 0.6 | 0.0934505214 | 170 s |
| claude-sonnet-5-5 | 77.4 | 72.8 to 81.5 | 742 of 959 | 0.0 | 0.6746465068 | 87 s |
| claude-opus-5-5 | 79.1 | 75.1 to 82.7 | 759 of 959 | 0.0 | 1.9810239833 | 111 s, 97 s |
| open-base | 58.7 | 52.5 to 65.1 | 563 of 959 | 0.4 | - | 16.4 s a call |
| gpt-4 | 87.8 | 83.9 to 91.2 | 842 of 959 | 0.0 | - | - |

- **P1** (open-base minus claude-haiku-5-5): -15.3 points, 98.3% interval -22.8 to -7.6: distinguishable on this benchmark
- **P2** (open-fine-tuned vs open-base): not run in this phase
- **P3** (claude-opus-5-5 minus claude-haiku-5-5): 5.1 points, 98.3% interval 1.2 to 9.2: distinguishable on this benchmark
