# Phase 3: the record checks

| Check | Passed | Found |
|---|---|---|
| Lock | yes | commit 5635a240a475: both locks match; commit 9669f86c5d23: both locks match; commit 9bb917668e63: both locks match; commit a62659a3413e: both locks match; commit ea76a849003d: both locks match |
| Complete | yes | eval-v1-base: 210 records; eval-v1-probe: 10 records; eval-v1-haiku: 210 records; eval-v1-sonnet: 210 records; eval-v1-opus: 210 records; eval-v1-haiku-run2: 210 records; eval-v1-haiku-run3: 210 records; eval-v1-haiku-run4: 210 records; eval-v1-haiku-run5: 210 records |
| Model | yes | eval-v1-base: {'nc-qwen3.5-4b-base': 210}; eval-v1-probe: {'nc-qwen3.5-4b-base': 10}; eval-v1-haiku: {'claude-haiku-5-5': 210}; eval-v1-sonnet: {'claude-sonnet-5-5': 210}; eval-v1-opus: {'claude-opus-5-5': 210}; eval-v1-haiku-run2: {'claude-haiku-5-5': 210}; eval-v1-haiku-run3: {'claude-haiku-5-5': 210}; eval-v1-haiku-run4: {'claude-haiku-5-5': 210}; eval-v1-haiku-run5: {'claude-haiku-5-5': 210} |
| Settings | yes | eval-v1-base: pin matches the gate's settings; eval-v1-probe: pin matches the base arm's settings and the probe's options; eval-v1-haiku: pin matches the gate's settings; eval-v1-sonnet: pin matches the gate's settings; eval-v1-opus: pin matches the gate's settings; eval-v1-haiku-run2: pin matches the gate's settings; eval-v1-haiku-run3: pin matches the gate's settings; eval-v1-haiku-run4: pin matches the gate's settings; eval-v1-haiku-run5: pin matches the gate's settings |
| After the tag | yes | eval-v1-base: 210 records read; eval-v1-probe: 10 records read; eval-v1-haiku: 210 records read; eval-v1-sonnet: 210 records read; eval-v1-opus: 210 records read; eval-v1-haiku-run2: 210 records read; eval-v1-haiku-run3: 210 records read; eval-v1-haiku-run4: 210 records read; eval-v1-haiku-run5: 210 records read |
| Test patients only where they belong | yes | 401 files read in dev/, 3405 in official/ |
| Local identity | yes | eval-v1-base: 210 replies, Ollama 0.40.22, digest 2270a565fa0d; eval-v1-probe: 10 replies, Ollama 0.40.22, digest 2270a565fa0d |
| Money | yes | eval-v1-haiku msgbatch_01M4RN3u1DoHPqUfqiw6iaiW: $0.09, line 2; eval-v1-sonnet msgbatch_01CUQB6hAUdUeWpHnG3r1SXT: $0.65, line 2; eval-v1-opus msgbatch_01FKvwSd4kzU5ke5i5VqAGEJ: $0.95, line 2; eval-v1-opus msgbatch_017ZVmRi5VCv5DdBVBfy5ggS: $0.95, line 2; eval-v1-haiku-run2 msgbatch_01CsqhuXi6kYyg4C88dhXSTE: $0.09, line 2; eval-v1-haiku-run3 msgbatch_01X3W58ZHMbHmjyogFDt826q: $0.09, line 2; eval-v1-haiku-run4 msgbatch_017rinKBb9S9p3fKa7LJVeup: $0.09, line 2; eval-v1-haiku-run5 msgbatch_013Li744DVudXtvg9z4tSvHC: $0.09, line 2 |
| Records never edited | yes | runs-check: 3806 tracked records, none modified or deleted, ever |
| Frozen files | yes | 29 frozen files match the lock |
