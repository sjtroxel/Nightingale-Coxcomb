# Phase 4 Part 1 — the checks before any rental

Phase 4 Part 1 IMPLEMENTATION doc §9.1 and §16a step 1. Each line dated; nothing here is a model call, and nothing was
sent anywhere but public reads.

## Claude's checks, 2026-12-17 ~8:20 AM CST (public Hugging Face and Ollama endpoints, from the laptop)

| Check | Found | Read from |
|---|---|---|
| **The teacher's file (D2)** | `bartowski/Qwen_Qwen3.5-27B-GGUF` at revision **`d7b113c40283f4d99f4eb0ec20d126ad653cc736`** (last modified 2026-05-19), not gated, card license **apache-2.0**, card `base_model` `Qwen/Qwen3.5-27B`. File **`Qwen_Qwen3.5-27B-Q4_K_M.gguf`, 17,984,872,928 bytes, SHA-256 `81657841d62f1821c748d0fea6c260b7d3508844fe4e9250253ef81c4e4d9edf`** (the tree's LFS hash; the pod's download is checked against it). The repo also holds the vision projectors (`mmproj-*`), which are not used: the teacher reads text only | `huggingface.co/api/models/bartowski/Qwen_Qwen3.5-27B-GGUF` and its tree at the revision |
| The repo has no `LICENSE` file | Only the card's `license: apache-2.0`. The publisher's `LICENSE` (Apache-2.0, 11,343 bytes) is in `Qwen/Qwen3.5-27B`; the committed training file in Part 2 carries Qwen's notice from there (scope decision 5) | the two trees |
| **The publisher's 27B** | `Qwen/Qwen3.5-27B` at `81a287ca484a5e71148f5beb7f367bb5286d70f9` (2026-11-20), apache-2.0. Since 2026-02-25 its commits change only `README.md`, `LICENSE` and a `new_version` pointer, **to Qwen3.6-27B** (commit `81a287ca`, "Add new_version pointer to Qwen3.6-27B"). *Correction: the doc's §2 first said "Qwen3.8-27B", from a fetched summary; the commit log says Qwen3.6.* `07` names Qwen3.5-27B and is frozen, so the teacher is unchanged | `api/models/Qwen/Qwen3.5-27B` and its commits |
| **The tokenizer (finding 8)** | The 27B's `tokenizer.json`: 12,807,982 bytes, **SHA-256 `5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42`, equal to the 4B's** (`local-token-counts.json`, `tokenizer.sha256`). So the existing counter counts the teacher's prompts too; the timing run still checks every call's `prompt_eval_count` against it. Its `chat_template.jinja` is 7,756 bytes, the 4B's size (not used: Ollama's `qwen3.5` renderer renders the prompt for both) | the 27B's tree at `81a287ca` |
| **Ollama 0.40.22 on the pod** | `https://ollama.com/install.sh` reads `OLLAMA_VERSION` (line 42: `DOWNLOAD_PARAM="?version=$OLLAMA_VERSION"`); the release asset `ollama-linux-amd64.tar.zst` for `v0.40.22` exists (HTTP 302 to the download) | the script; GitHub releases |

## His checks (§9.1), to do before the terminate test

1. **Price:** the 4090's community and secure hourly rates in his RunPod console, that day: **2026-12-17 ~11:15 AM,
   legacy deploy flow: Community Cloud RTX 4090 $0.34/hr (24 GB VRAM, 46 GB RAM, 16 vCPU, "Low" availability);
   Secure Cloud RTX 4090 $0.89/hr, "Unavailable"** (the morning's $0.69 secure figure was stale; the new deploy flow
   shows only the secure price, $0.89, with container disk $0.007/hr per 50 GB). Secure cards with stock that hour, for
   the record: A40 48 GB $0.59, RTX A6000 48 GB $0.69, L4 24 GB $0.69 (all "Low"). The card is stage 2's, not stage
   1's. At $0.34 the Part 1 rental's timer-bounded worst case is about $1.36 plus disk.
2. **Deposit:** prepaid **$8.00, no more**, auto-pay off. The console's minimum deposit: **"The minimum transaction is
   $10"** (Billing, 2026-12-17 ~10:54 AM). **His call, ~10:59 AM: deposit $10, and $8 stays the spending stop** (the
   ledger's lines 3-4, the size rule's R and the cut rule are unchanged; the other $2 is unused and not refundable).
   Deposited 2026-12-17 ~10:58 AM: **balance $10.00, Auto-Pay "Disabled"**, one card saved, spend rate $0.000/hr. The
   account's Usage Limits tab has no spending cap, only concurrency (Starter tier: 8 GPUs at once), so Runpod's own
   $0 stop now sits at $10, behind the dead-man timer and his terminate. Signed in through GitHub; Runpod MFA left off
   (his call: the login is GitHub's, prepaid, no auto-pay). Runpod's agent setup (`agents.runpod.io`) declined: it
   would let Claude create pods, against smaller choice 1. No API key made.
3. **The zero-balance rule** as his console or billing page states it: **the Billing page does not state it.** His
   settings page: a low-balance email below $5.00 "and a console alert when your Pods are about to be force-stopped".
   Runpod's docs (the IMPLEMENTATION doc §2, read that morning): pods without a network volume are terminated at $0.
4. **SSH:** a new `ed25519` key (`~/.ssh/nc-runpod`), its public half on the console's credentials page; whether
   community 4090 listings show a public IP with TCP 22: _____
   **Key done 2026-12-17 ~11:09 AM:** `~/.ssh/nc-runpod` made on the laptop (ed25519, no passphrase, fingerprint
   `SHA256:LU8089eWV0/IqBR20HpQ3PjGpNcbsNOHMahnERv6kUw`); its public half added on Credentials, SSH public keys, named
   `nc-runpod` (the console shows the name and date, no fingerprint; the first SSH login proves the match).
   **Public IP, 2026-12-17 ~11:18-11:22 AM:** the legacy flow has a "Public IP" filter. With it ticked (Community
   Cloud, any internet speed) **the 4090 was "Unavailable"**; unticked, it had shown $0.34 "Low" minutes earlier
   (with the internet-speed filter at "Med - 400 Mb/s" it was also hidden). Availability moves by the minute; the
   rental waits for a community 4090 with a public IP, checked free at other hours. Not decided: if none appears, a
   Secure Cloud 4090 ($0.89, unavailable that hour) or a community RTX 5090 (32 GB, $0.69, "Low") are the candidates,
   decided with real listings (the card is stage 2's). The terminate test does not need a 4090: the cheapest
   community card with a public IP proves the timer, the key and full SSH at once.
   **With Public IP ticked, ~11:24 AM (Community, any speed), priced and listed:** RTX 3070 8 GB $0.13, RTX 3090
   24 GB $0.22, V100 16 GB $0.23, RTX 3090 Ti 24 GB $0.27, RTX 5080 16 GB $0.39, A100 SXM 80 GB $1.39, H100 NVL 94 GB
   $2.59 (all "Low"); 4090 and 5090 "Unavailable".
5. **The ledger:** a `balance` row for `gpu` with the deposit. **Done 2026-12-17: $10.00.**

## The terminate test (§9.2, D5), 2026-12-17 ~11:30-11:40 AM CST: PASSED

- **The pod:** `nc-terminate-test`, Community Cloud, Public IP ticked, 1x RTX 3070 (8 GB) at $0.13/hr plus disk
  $0.003/hr, On-Demand, template Runpod PyTorch 2.4.0 (`runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04`),
  container disk 20 GB, **volume 0, no network volume**, Jupyter off. The console warned of a CUDA mismatch (the host
  runs CUDA 13.0, the template lists 12.4-12.9; no GPU was used) and of the host's removal from Runpod from Dec 19
  (irrelevant to a ten-minute pod; the rental avoids a host with maintenance inside its window).
- **Full SSH works:** the Connect panel listed "SSH over exposed TCP (Supports SCP & SFTP)", `root@64.119.209.250 -p
  21744`. `scp` with `~/.ssh/nc-runpod` copied `pod.sh` (9,350 bytes, the committed and locked file; no password
  asked: **the key matches**); `ssh` logged in (Ubuntu 22.04.5, `root@5b6b15ef6d0e`).
- **The timer:** `bash pod.sh deadman 2` printed `armed: pod 6afqpngb6a2tjn is deleted at 17:36 UTC (2 min)` (the ID
  equals the Connect panel's). At 17:36 UTC the session ended, "Connection to 64.119.209.250 closed by remote host";
  the log's status line did not reach the screen first (the pod was gone before the script could print it).
- **Passed:** afterwards **the Pods list is empty** (a stopped pod would still be listed, as "Exited") and the spend
  rate is **$0.000/hr**: the pod-scoped key may delete its own pod, so **the `runpodctl stop` fallback was not
  needed and D5 (a) stands.** Cost: **$0.01** ($10.00 to $9.99), ledger line 4.
- **Confirmed by the console's Audit logs** (read ~11:41 AM): "created a Pod 6afqpngb6a2tjn" and "created an API key"
  at 11:30:21 AM; **"deleted a Pod 6afqpngb6a2tjn" and "deleted an API key" at 11:36:24 AM**, the timer's minute.
  The key is the pod-scoped one Runpod makes with each pod (he made none): **it is deleted with its pod**, so no
  credential outlives the rental.

## The dashboard, after each rental

- **After the Part 1 rental, 2026-12-17 ~4:30 PM CST** (read back that afternoon): the Pods list empty, spend rate
  $0.000/hr, balance **$9.19** (the rental $0.80; ledger line 4). Detail: `toy-run.md` §1.
- **Re-checked 2026-12-18 ~9:15 AM CST (his read of the console):** **no pods, no network volumes**, spend rate
  **$0.000/hr**, balance **$9.19**. Nothing on the account bills. This is Part 1's last dashboard line (DoD 7).

# Phase 4 Part 2 — the day's live checks (Part 2 IMPLEMENTATION doc §2's last row, step 1)

## Claude's checks, 2026-12-18 ~12:05 PM CST (public endpoints and the laptop's own settings)

- **The teacher's file is unchanged:** `bartowski/Qwen_Qwen3.5-27B-GGUF` at revision `d7b113c4...` still serves
  `Qwen_Qwen3.5-27B-Q4_K_M.gguf`; the response's `X-Repo-Commit` is the pinned revision, `X-Linked-ETag` is stage 1's
  SHA-256 `81657841...`, `X-Linked-Size` 17,984,872,928 bytes. (The pod still checks the SHA-256 after download.)
- **Ollama 0.40.22 still downloads by `pod.sh ollama`'s path:** `install.sh` still honours `OLLAMA_VERSION` as
  `?version=`; `ollama-linux-amd64.tar.zst?version=0.40.22` redirects to GitHub release `v0.40.22`, 1,681,162,041
  bytes.
- **D5's frozen training versions all still exist:** of `benchmark/arm5/pip-freeze-train.txt`'s 118 pins, the 116
  PyPI pins all have files on PyPI and none is yanked; `torch==2.14.1+cu126` and `torchvision==0.29.1+cu126` have
  `cp311` `manylinux_2_28_x86_64` wheels on `download.pytorch.org/whl/cu126` (the pod's Python is 3.11.10,
  `toy-run.md`). *Not checked:* a full resolve on the pod's Python, which happens at rental B.
- **The laptop's power settings** (`powercfg`, read from WSL; Balanced scheme; **Modern Standby**, S0 Low Power Idle):
  on AC, **sleep after: never**, **hibernate after: 15 minutes**, screen off after 15 minutes; on battery, sleep after
  25 minutes. Microsoft's docs: on Modern Standby the hibernate timer runs from sleep, and sleep is "never" on AC, so
  an idle laptop on AC should not hibernate. **Not settled for this machine:** whether screen-off alone enters
  standby (reported on some machines), and the lid-close action (its query returned nothing). **So the runbook
  (step 3) keeps the laptop plugged in, the lid open, and a keep-awake running for each long run.**

## His checks, at the deploy (not now: availability changes by the hour)

- RunPod's price and availability for a community RTX 3090 with a public IP, at rental A's deploy; D6's fallback
  (any 24 GB-or-larger card up to $0.40/hr, cost re-projected first) if none.
