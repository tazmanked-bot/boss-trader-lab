# CODEX 040 Hotfix 1 — namespace qualification validity

2026-11-29, Asia/Taipei. [Owner authorization](https://github.com/tazmanked-bot/boss-trader-lab/issues/75#issuecomment-7251497432). Parent: Draft PR #76 at `ac50e9167bfa23aabab98b0ddc9afb94e85cae02`. Append to the existing draft; no rebuild or new branch/PR. PRs #74/#72/#70 stay unchanged. Native execution/inference/AEP Gate B HOLD; BUY AUTHORIZATION NONE; NT$0.

## Exact scope

Only `research/runtime_activation_040.py` and its tests change, plus this delivery report. The code diff adds `QUALIFICATION_SECONDS=600` and uses it in the immutable plan, policy validation, namespace receipt age check and continuous smoke guard. Non-namespace receipts keep120s. Receipt timestamps are never rewritten or reset. No approval, host/observer, integrity, argv, CPU/boot, resource, STOP, cleanup or one-shot implementation changes.

| Check | Validity / bound after hotfix |
|---|---|
| Namespace qualification | 0–600s inclusive from original result `created_at`, recorded at qualification start before host proof/child |
| Smoke approval | Existing120s creation/expiry checks; ongoing guard still requires current time strictly before expiry |
| Other phase receipts | Existing120s |
| Plan | Existing1800s from plan creation |
| Host and recorder heartbeat | Existing15s TTL, same current binding required |
| Child limits | Unchanged wall30s/CPU20s,3GiB memory/swap0/PIDs8/one CPU/nice10/output8KiB; current headroom>=4GiB |

Old120-policy plans are refused. Existing code-hash/plan binding also prevents old plans or stopped/expired approvals from becoming valid under new code. The owner's prior `attempt1` plan and consumed namespace attempt are historical evidence, not candidates for extension. No old file was changed here.

## Verified tests

```sh
python -B -m unittest discover -s tests -p test_runtime_activation_040.py -v
# 68 PASS,5.597s
python -B -m unittest discover -s tests -v
# Python3.12.14:935 PASS,21.858s
/usr/bin/python3 -B -m unittest discover -s tests -v
# Python3.13.5:935 PASS,18.873s
node tests/test_paper_029.cjs
# 26 checks PASS
node tests/test_restore_030.cjs
# 14 checks PASS
node tests/test_market_031.cjs
# 8 controlled groups PASS
```

Eight new deterministic tests cover ages120.001/599.999/600 accepted without timestamp mutation,600.001 and future timestamps refused, fresh smoke approval/guard at qualification age599, old120-policy rejection, approval expiry after120 inside a valid namespace, namespace expiry during smoke despite fresh approval, approval expiry during smoke despite valid namespace, non-namespace120s preservation and restarted/stale supervision refusal. The prior expired-plan, one-shot replay, STOP, integrity and resource tests remain passing. The previous stale-qualification fixture changes from121s to601s; its foreign-binding and failed-result cases remain. Inherited Python3.13 SQLite warnings remain unsuppressed.

These are offline synthetic tests, including mocked namespace/native capture and host/cgroup evidence. No staged CLI, native tokenizer, model, rebuild, target supervisor or target qualification was executed by Codex. Original CODEX040 report/JSON remain historical baseline evidence at the parent commit; this report records hotfix results and supersedes only their120s qualification guidance.

## Actual owner evidence versus fresh requirements

The authorization reports actual parent-head namespace PASS: four host heartbeats/16s, child exit0,wall0.117663872s,CPU0.079112s,peak1,310,720 bytes,complete measurements/reap/empty cgroup,stderr0. Subsequent smoke approval refused expired qualification; execute lacked approval; no native smoke occurred. These are owner-reported observations, not Codex-reproduced measurements. They are preserved, not reissued or relabeled as new-policy evidence.

## Supervisor lifetime interaction and minimal fresh setup

The earlier example ran supervisors for600s starting before namespace qualification. Their end can therefore precede namespace-start+600. The validity extension does not keep a stopped supervisor alive and cannot override heartbeat, binding, approval or plan expiry.

For a later reviewed fresh attempt, choose1200s for both existing foreground supervisors. This is an invocation of their existing duration options, below their unchanged7500s maxima; no defaults or protocol limits change. Prepare shortly before starting supervision and qualify promptly. The effective remaining window is the earliest of plan-start+1800, namespace-start+600, smoke-approval expiry and active supervision. The16s host proof, qualification, review and subsequent revalidation all consume time;600s is not an additional interval after completion. Leave time for preflight and the bounded child. No renewal, timestamp reset, automatic retry or approval reissue is provided.

Only after owner/BOSS AI review, validate the new head and focused tests in the reviewed checkout:

```sh
git rev-parse HEAD
/usr/bin/python3 -B -m unittest discover -s tests -p test_runtime_activation_040.py -v
```

Prepare a new scope using existing Build3/private model. Default dry-run; add `--apply` only for reviewed preparation. These policies reflect the owner's explicit local-attestation/publisher-reference acceptance, not native authorization:

```sh
/usr/bin/python3 -B -m research.runtime_activation_040 prepare \
  --build-job /home/tazmanked/boss-runtime-037/attempt-038-build3 \
  --model /home/tazmanked/boss-models-039/qwen2.5-1.5b-instruct-q4_k_m.gguf \
  --job /home/tazmanked/boss-runtime-040-attempt2 \
  --host-directory /home/tazmanked/boss-host-040-attempt2 \
  --review-ref OWNER_AUTH_75_HOTFIX_1 \
  --accept-local-build --accept-publisher
```

Use the exact new applied preparation SHA below. Do not reuse the old `df8c6ef3...` plan, its directories, STOP/session/qualification or approval files. Do not edit an inventory or change artifact/model permissions to satisfy a refusal.

Separate Debian foreground observer terminal:

```sh
/usr/bin/python3 -B -m research.recorder_health_037 \
  --config /home/tazmanked/boss-runtime-040-attempt2/observer-config.json --seconds 1200
```

Separate Windows PowerShell terminal, using the actual reviewed guest checkout and previously verified SSH/key/known-hosts/VM settings:

```powershell
.\research\windows_038\HostSupervisor038.ps1 `
  -GuestRepo '/home/tazmanked/boss-trader-lab' `
  -GuestPlan '/home/tazmanked/boss-runtime-040-attempt2/plan.json' `
  -PlanSha256 'EXACT_NEW_PLAN_SHA' `
  -VmUuid 'EXISTING_REVIEWED_VM_UUID' -Seconds 1200
```

Retain any previously required existing `-IdentityFile`/`-KnownHosts` options. No `-NewSession` or stale-evidence replacement is needed with new directories.

For a separately reviewed harmless namespace attempt, with both supervisors alive:

```sh
/usr/bin/python3 -B -m research.runtime_activation_040 execute \
  --plan /home/tazmanked/boss-runtime-040-attempt2/plan.json \
  --phase namespace --expected-plan-sha EXACT_NEW_PLAN_SHA --owner-execute
```

This consumes a fresh namespace attempt, including the existing16s host proof. Return its private summary for review. Native smoke remains HOLD and needs separate owner approval; its approve/execute commands and120s expiry are unchanged. Tokenization/inference remain technically refused. Do not repeat full935-test desktop validation or rebuild. If any deadline, STOP, drift or supervision failure occurs, retain evidence and HOLD; do not revive or reuse that scope.

No changes to Windows scripts, observer, recorder, original sources/artifacts/models, AEP, strategies, ZUMERAVO, system settings, workflows or resource ceilings. No native execution, inference, downloads/installations, live requests, trading, deployment or merge. STOP FOR OWNER AND BOSS AI REVIEW.
