# BOSS-TRADER-RUNTIME-ACTIVATION-040

2026-11-29, Asia/Taipei. Issue #75. Implementation/synthetic testing delivered; actual native execution and genuine inference HOLD. NT$0. STOP FOR OWNER AND BOSS AI REVIEW.

Baseline: Draft #74, `f8c1139da5034c3cf5cc84a5a8f95f235f082101`, tree `161eb39b618de62f32a9151007246f0294f5c185`. New stacked work only; #74, #72 (`3e57bb7764f8ab9c70fe736e10547f0a189fdd1f`) and #70 (`4f5cbd8dbeceee05017126b1f11071ee6d06e7d6`) stay unchanged, draft/unmerged. README and SECURITY reviewed; baseline contains no AGENTS.md. All inherited implementation and instruction files are unchanged.

## Outcome and exact boundary

The executable path now prepares an immutable private runtime plan, verifies the existing Build 3/private model, qualifies its file-only namespace using pinned harmless system substitutes, and collects bounded separate streams and resource/cleanup measurements. After separate owner approval it can execute exactly one `llama-cli --version` smoke, never an arbitrary command. No native command was executed by Codex.

Tokenization and first-response execution are deliberately unavailable. Source review found that this pinned CLI is an embedded HTTP/chat client rather than the older direct-completion driver presumed by the prior argv blueprint. The safe next executable milestone is namespace qualification and a separately approved version smoke. A native token/stop adapter remains unfinished; this report does not claim that all model-phase objectives are complete.

## Evidence classification

| Evidence | Reference | Supported finding / limitation |
|---|---|---|
| Owner target observations | [Issue #75](https://github.com/tazmanked-bot/boss-trader-lab/issues/75) | Historical owner observations, not Codex-reproduced target receipts |
| Successful Build 3 | Plan canonical SHA `269d5214f95ce71d1aac03ab14968964baca65c481fb2ed6ca0f62c6c6287335`; plan-file SHA `792b55448b6aa6f03cfdcef2d1a816b01e25ff575791917ae8d7b4a6f99c7aaa`; result-file SHA `bbd963f9a5ef02407a25003f2dfaebb6d56b64edd38ccfae707cb7bbfc8449a2` | Exact hashes are enforced in fresh preparation/revalidation. Owner reports 9 local ELFs,12 aliases,5 system libraries,11 loader destinations; elapsed761.033s, cleanup PASS. Local attestation, not independent reproducibility |
| CLI | SHA `63c11f7f5d32d341e8cfd20e915f8d1f50fe88181f094b55015b7c74d1e1952e`, 1,256,008 bytes | Stage reused in place, read-only; native execution remains unperformed |
| Verified private model | `/home/tazmanked/boss-models-039/qwen2.5-1.5b-instruct-q4_k_m.gguf`; SHA `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`, 1,117,320,736 bytes | Owner reports fresh 039 inspection, directory0700/file0400, GGUFv3/qwen2/filetype15/339 tensors, types0/12/14, data_start5950496. Original and private copy untouched here |
| Publisher reference | [Official Qwen LFS revision](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/commit/dd26da440ef0330c47919d1ecae0966d24022222), [license](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/blob/a615a81362316d7b9f5a7a9c4313adfdf9b54588/LICENSE) | Prior039 independent publisher reference matches reported local hash; Apache-2.0, not signed attestation or universal rights clearance |
| CPU/recorder/memory | Issue #75 | Owner reports both guest CPUs AVX/AVX2/F16C/FMA/XSAVE, point-in-time availableRAM5,696,057,344 bytes and healthy idle S3 collection. Direct XCR0/native instructions and physical hardware remain unverified; fresh measurements required |
| New deterministic suite | `tests/test_runtime_activation_040.py` | 60 PASS; inert ELF/model files, synthetic procfs, injected host/cgroup bindings explicitly distinct from target qualification |
| Actual harmless process | `docs/evidence/runtime-activation-040-synthetic.json` | Separate Python stdout/stderr, exit0, elapsed/reaping/digests genuinely measured; CPU/peak/cgroup/token metrics null rather than fabricated |
| Actual cloud namespace availability | Bounded Bubblewrap check below | Refused before intended child execution; no security bypass. Does not contradict historical owner qualification or qualify the new owner runtime namespace |

## Source-anchored CLI finding

Pinned upstream commit `0978a6e9022fb9bd6874b86154ee304e81929b9f`, tree `5e472b707005dec79feedd0942c3814fb88b9a6d`:

- [common/arg.cpp:1401](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/common/arg.cpp#L1401): `--version` prints build information and exits during argument parsing. The preceding native startup still needs separate authorization; it is not an offline Python test.
- [tools/cli/cli-context.cpp:122](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/cli/cli-context.cpp#L122): local startup calls the embedded server.
- [tools/cli/cli-server.h:35](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/cli/cli-server.h#L35) chooses a free port, starts `llama_server` in a thread, and uses `http://127.0.0.1:<port>` at line59.
- [tools/cli/cli-context.cpp:351](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/cli/cli-context.cpp#L351) constructs a streaming chat request. Lines365–378 consume SSE and retain prompt/generated rates; the callback does not expose actual token counts and finish reason as a stable machine-readable CLI receipt. UI output also includes banner/prompt/display text. The registered legacy `--verbose-prompt` flag alone establishes none of these measurements.

Isolated loopback HTTP is not itself an external market request or a reason to weaken network isolation. The blocker is the absence of a reviewed bounded adapter for this actual CLI's chat/output/token/termination behavior. No port activation, loopback experiment, CLI invocation or tokenizer was attempted here. The old039 blueprint remains unchanged but is not dispatched for inference.

A compact proposed first milestone uses the same 64-token ceiling and tiny fixed fictional candle prompt, returning only `{"status":"RESEARCH_ONLY","authority":"NONE"}`. Its purpose would be transport/schema completion, not an analyst-v1 judgment. It does not remove fields from or substitute for the existing AI Analyst contract. It is unexecuted, has no measured token count, and is not asserted to fit. The full analyst-v1 64-token concern remains HOLD. No estimated byte/token conversion becomes evidence, and no limit increase or automatic fallback exists.

## Executable implementation

New files: `research/runtime_activation_040.py`, `research/runtime_worker_040.py`, `research/runtime_probe_040.sh`, `tests/test_runtime_activation_040.py`, this report and two JSON evidence files. No existing module, Windows script, observer, strategy, model or scanner changed.

Preparation defaults to dry-run. `--apply` creates only a new0700 job and sibling0700 host directory,0400 immutable plan/prompt/schema/observer-config, and private empty home/tmp/evidence directories. The observer configuration uses a new `job/evidence/recorder-health.json`, leaving historical evidence, STOP files, authorizations, sessions and original config untouched. Actual Build3 stage/model and their fresh identities are bound in place; no copy or compilation occurs.

Preparation binds exact Build3 plan/result/source pins, full current039 artifact/alias/loader inspection, private model SHA/layout, current tools/code identities/hashes, CPU/boot, config, prompt/schema, fixed per-phase argv, nonce and review policy. Local-build attestation and publisher/license acceptance default false. Smoke approval requires explicit acceptance in the immutable plan. An owner choosing those narrow experimental policies is not asserting independent reproducibility, a signature, model quality or trading readiness; CODEX035 provisioning/executor remains unchanged and disabled. Do not edit a plan to flip acceptance flags.

Namespace qualification uses the exact039 file-only runtime/model/prompt/loader mount list. Its only overlay is three pinned read-only files: existing `/usr/bin/dash`, existing `/usr/bin/readlink`, and the fixed shell probe. Their ELF dependency/interpreter closure must fit the same explicitly reviewed system files; no ldd execution or broad host-directory bind is used. The probe checks actual mountinfo ro flags and readability for every intended file, distinct net/PID namespaces, only-loopback interfaces, absence of host credential trees/secret environment and successful child wait. It never attempts writes against original stage/model files. The interpreter overlay is not a claim that the runtime itself has been loaded: loader compatibility is the separate smoke phase.

All phases reuse unshare-all, cap-drop, clear environment, private disk-backed job scratch, cgroup delegation/ancestor/headroom checks, single-executor lock and inherited fresh recorder/Windows evidence validation. The unchanged038 protocol already accepts a generic exact plan with job/config/host/tools; the new plan satisfies those bindings. No protocol relaxation, alternative receiver command or Windows script update is needed.

Namespace qualification first reuses038's16-second/at-least-three-heartbeat proof, then performs one bounded child attempt. The same fresh binding/proof can be reused for smoke within120 seconds; there is no second qualification loop. Fresh plan lifetime is1800s. Approval expires after120s and is checked during execution; old/foreign/restarted observer/host bindings, STOP, code/CPU/tool/file/alias drift and insufficient RAM all refuse or kill/reap. Attempts remain spent after failure; no automatic retry or cleanup of foreign scopes.

Smoke requires its own explicit later owner authorization, review reference, exact phase/plan/argv/qualification/session hashes, expiry, one-attempt file and approval pin. Only `/runtime/bin/llama-cli --version` is reachable. Changing or extending argv refuses. Same-UID/root/SSH-credential-holder malicious forgery remains outside the inherited trust model; the private local ledger is not a digital signature or hardware attestation.

The new collector keeps distinct stdout/stderr under a combined8192-byte cap, parent wall watchdog, aggregate cgroup CPU, peak memory/events, exit/error, direct-child reap and empty-cgroup evidence. Streams are hashed and stored only in0600 private files. Missing measurements, OOM/max events, cleanup failures or malformed receipts cannot produce an accepted qualification. Native token counts, EOS/length stop reason and truncation remain null/unavailable for model phases, which are technically refused.

Unchanged ceilings: one thread/one CPU, context2048, output64, batch64, wall30s, CPU20s, child memory3GiB, swap0, PIDs8, nice10, combined output8KiB, at least4GiB current available RAM. The internal launch worker adds a stricter child file-size limit0 and64 descriptors; no cap was widened. Cold model load, CLI thread needs, actual inference memory/latency and schema completion remain unmeasured. If a real attempt hits a limit it fails; any revision needs a separate evidenced owner decision.

## Tests and actual diagnostic outputs

```sh
python -B -m unittest discover -s tests -p test_runtime_activation_040.py -v
# Ran 60 tests in 4.829s; OK
python -B -m unittest discover -s tests -v
# Python3.12.14: Ran 927 tests in 21.450s; OK
/usr/bin/python3 -B -m unittest discover -s tests -v
# Python3.13.5: Ran 927 tests in 20.039s; OK
node tests/test_paper_029.cjs
# 26 checks passed
node tests/test_restore_030.cjs
# 14 checks passed
node tests/test_market_031.cjs
# 8 groups passed; controlled dependencies, not native browser evidence
/usr/bin/dash -n research/runtime_probe_040.sh
# exit0
python -B -m research.runtime_activation_040
# REAL_NOT_RUN; native execution HOLD; tokenization/first-response blocked
```

Python3.13 reports ten inherited SQLite ResourceWarnings; none suppressed. Full tests are offline. Safety cases cover wrong phase/argv, absent/forged/extra/stale approvals, replay, foreign binding and proof, code/tool/model/alias/loader/config drift, actual harmless subprocess wall/output/nonzero/observer-loss/reap behavior, CPU/memory event and cleanup refusals, missing/malformed measurements, and real shell logic over clearly synthetic procfs text. Injected resource tests do not establish genuine kernel resource enforcement on the target.

Actual cloud availability diagnostic (no mounted stage/model or intended child execution):

```sh
/usr/bin/bwrap --unshare-all --die-with-parent --new-session --cap-drop ALL --clearenv --dir /work -- /not-present
# exit1: bwrap: loopback: Failed to create NETLINK_ROUTE socket: Operation not permitted
```

No bypass attempted. Actual runtime namespace/cgroup/native qualification remains owner-side UNVERIFIED. The synthetic JSON records both a mocked namespace/smoke control flow and an actual harmless Python capture, with scope labels distinguishing them. Neither is genuine AI output.

## Minimal owner sequence — only after review and separate authorization

Do not rebuild, reinstall, repeat the old839-test validation or run a blanket927-test desktop suite. Keep all private evidence local. No source/model/inventory permission changes are required; a refusal is evidence to review, not permission to weaken a gate.

Read-only validation in the new reviewed checkout:

```sh
git rev-parse HEAD
/usr/bin/python3 -B -m unittest discover -s tests -p test_runtime_activation_040.py -v
/usr/bin/python3 -B -m research.runtime_activation_040
```

After the owner accepts the specific local-build and publisher-reference policies, prepare a fresh scope. This command defaults to dry-run; add `--apply` only for reviewed private preparation. Do not reuse existing paths or historic STOP directories:

```sh
/usr/bin/python3 -B -m research.runtime_activation_040 prepare \
  --build-job /home/tazmanked/boss-runtime-037/attempt-038-build3 \
  --model /home/tazmanked/boss-models-039/qwen2.5-1.5b-instruct-q4_k_m.gguf \
  --job /home/tazmanked/boss-runtime-040-attempt1 \
  --host-directory /home/tazmanked/boss-host-040-attempt1 \
  --review-ref OWNER_REVIEW_REFERENCE \
  --accept-local-build --accept-publisher
```

Applied preparation prints the new exact `plan_sha256`. Copy it as `EXACT_NEW_PLAN_SHA` below and into the existing Windows command. Do not substitute any Build3 hash. If those policies are not accepted, omit flags and retain HOLD. Preparation re-hashes/validates the existing bytes; it does not load the model.

For an owner-authorized harmless namespace attempt, first run the existing independent observer as a bounded foreground process in a separate Debian terminal, using the generated fresh private config. This is a new evidence process, not a recorder service modification:

```sh
/usr/bin/python3 -B -m research.recorder_health_037 \
  --config /home/tazmanked/boss-runtime-040-attempt1/observer-config.json --seconds 600
```

Then run unchanged Windows supervision from the reviewed script checkout, with the existing verified SSH/known-hosts/key/VirtualBox settings. Use the actual reviewed guest checkout and existing VM UUID; do not generate keys or change networking:

```powershell
.\research\windows_038\HostSupervisor038.ps1 `
  -GuestRepo '/home/tazmanked/boss-trader-lab' `
  -GuestPlan '/home/tazmanked/boss-runtime-040-attempt1/plan.json' `
  -PlanSha256 'EXACT_NEW_PLAN_SHA' `
  -VmUuid 'EXISTING_REVIEWED_VM_UUID' -Seconds 600
```

Supply the same existing `-IdentityFile` / `-KnownHosts` options previously validated if needed. Fresh directories make `-NewSession`/`--replace-stale` unnecessary; do not restart an old stopped session.

In the Debian command terminal, with both bounded supervisors alive:

```sh
/usr/bin/python3 -B -m research.runtime_activation_040 execute \
  --plan /home/tazmanked/boss-runtime-040-attempt1/plan.json \
  --phase namespace --expected-plan-sha EXACT_NEW_PLAN_SHA --owner-execute
```

This performs the host proof once and runs trusted substitutes only. It does not authorize smoke/inference. If PASS, native smoke still requires a **separate owner decision**, then these two explicit commands within the120-second qualification/session window:

```sh
/usr/bin/python3 -B -m research.runtime_activation_040 approve \
  --plan /home/tazmanked/boss-runtime-040-attempt1/plan.json \
  --phase smoke --review-ref SEPARATE_OWNER_SMOKE_APPROVAL --authorize-native
/usr/bin/python3 -B -m research.runtime_activation_040 execute \
  --plan /home/tazmanked/boss-runtime-040-attempt1/plan.json \
  --phase smoke --expected-plan-sha EXACT_NEW_PLAN_SHA --owner-execute
```

These are future reviewed commands, not authorization granted by this delivery. If expiry, STOP, drift or failure occurs, retain the spent attempt and evidence; do not loop/reissue approvals or delete scope evidence. A new reviewed attempt is required. Ctrl+C ends each foreground supervisor; host/observer loss revokes admission. A new job `STOP` file may also request fail-closed abort; never delete historical STOP files. No automatic cleanup of foreign scopes is provided.

## Outstanding blockers and precise decisions

1. Owner/BOSS AI review of this Draft PR, followed by separate authorization for the bounded fresh namespace attempt and, if accepted, one `--version` smoke. No actual target or native run has occurred here.
2. Real namespace/loader/cgroup measurement results, fresh host/observer bindings and current headroom. Historical Build3 success does not establish these for040; cloud namespace refusal cannot establish target failure either.
3. A reviewed adapter for this exact embedded CLI must expose actual prompt/generated counts and finish reason, produce an unambiguous bounded compact response and preserve file-only isolated execution. Until then tokenization/first-response remain technically refused. Smallest subsequent implementation decision: scope that existing-runtime measurement adapter after smoke evidence, with no rebuild or cap increase presumed. Do not issue another inference approval against the old039 argv.
4. The64-token full analyst schema, cold-start30s/20s feasibility, native instruction behavior and physical host uncertainty remain unresolved. Numerical validation, reasoning quality, market performance and trading readiness are separate, unperformed milestones.

Recommendation: review and qualify the delivered preparation/namespace/smoke path; retain model-phase HOLD. Preserve AEP Gate B HOLD and BUY AUTHORIZATION NONE. No compilation, staged runtime/CLI/tokenizer/model invocation, native instruction probe, installation/model download, exchange request, OS/VM change, strategy/observer/recorder/AEP/original-file/ZUMERAVO modification, workflow dispatch, deployment, merge or expenditure occurred. Tests used existing harmless Python/shell tools as explicitly labeled. STOP FOR OWNER AND BOSS AI REVIEW.
