# BOSS-TRADER-CODEX-044 — parent-controlled model-free Stage A

Implementation delivered for Issue83. **Actual Stage A execution HOLD pending
separate owner approval.** Stage B/C/D, llama loading, tokenization, inference and
AEP Gate B remain HOLD. BUY AUTHORIZATION NONE. Additional spending NT$0.

Baseline PR82: `5704595d2d8937897d78f323e4a9a703640de09c`.
New stacked draft; original files and PR82/80/78/76/74/72/70 unchanged/unmerged.
The full issue and repository README/SECURITY were read; baseline tree has no
AGENTS.md. All261 locally available inherited blobs match the GitHub base tree.
Four inherited dashboard PNGs are unavailable locally through the text connector;
the new Git tree preserves their original blobs without modification.

## What works in the implementation

`research/stage_a_044/controller.py` provides real `prepare`, `approve`, `execute`
commands and an idle default status. Unlike043, the new owner-operated Stage A
path is not an unconditional disabled stub. No actual qualification was executed
by Codex. Tests replace only the system boundary/ctypes with explicit doubles;
CLI execution has no synthetic mode or injected-metrics input.

- Separate fixed worker: new deterministic ZIP_STORED bundle containing only
  research package initializers, source-derived layout data, worker and fixed
  entry point. No generic model bridge, llama symbols, model APIs or callable
  user-supplied callback/code/command interface. Native FFI import exists only in
  its fixed `--ffi` branch after parent-launch/isolation checks.
- Stage A checks Python primitive widths/alignment, every struct size/alignment/
  field offset and six fixed progress/abort/eval callback roundtrips. Callback
  objects remain strongly referenced until the six calls finish. Python layout
  measurements **are not compiled C ABI proof**; no llama defaults/compiled probes.
- Distinct `--namespace` child performs the same interpreter/file namespace checks
  without ctypes import or callback execution. Both modes have explicit separate
  owner approval and one-shot attempt records. It checks actual net/PID namespace
  differences, loopback-only interface list, exact intended RO file mounts,
  hidden host/credential/model/runtime directories, cleared environment,
  isolated Python flags, CPU affinity/nice and kernel-reported rlimits.
- Parent uses the unchanged040 collector function body: gate pipe before cgroup
  attach/release, fixed exec/resource wrapper, bounded separate stdout/stderr with
  combined8KiB ceiling, wall/CPU watchdog, exit/signal, descendant tracking,
  kill/reap/empty-cgroup and actual cgroup CPU/memory/event/limit measurements.
  Missing metrics, nonzero/fatal signal, stderr, overflow or uncertain cleanup
  cannot produce PASS. A cleanup poison prevents a subsequent phase launch.
- Private cgroup has memory3GiB, swap0, PIDs8, oneCPU quota and oom-group enabled
  before attaching the gated child; parent holds the existing delegation-inode
  lock across attempt/cleanup. It never enables controllers or changes system
  configuration; required existing delegation absence is a refusal.
- Exclusive immutable attempt file precedes child launch. Approval binds phase,
  scope/argv/profile/worker, current host/observer binding, prerequisite receipt,
  review reference and random nonce. Captures and sealed results persist privately.
  No retry/overwrite, synthetic043 receipt reuse or automatic activation.
- Continuous STOP, code/dependency identity, source closure/bundle/aliases,
  interpreter/tools, boot/CPU, current independent recorder health, authenticated
  Windows receiver binding and >=4GiB headroom checks. Full hashes/profile checks
  happen before and after the bounded execution. Ancestor ownership/modes and
  access/default ACL refusal are preserved.

Implementation files: `controller.py`, `profile.py`, `worker.py`, `data.py`,
`kernel.py`, `supervision.py`, `cpu.py`, `safety.py`, `reuse-sources.json` and package
initializer. Tests: `tests/test_stage_a_044.py`. Results/demo alongside this report.

## Reuse and the supervisor import correction

Directly importing040 would eagerly import035 provisioning, whose top-level
`import ctypes` performs native CPython/libffi setup. That would defeat a
model-free supervisor/harmless phase. Inherited files were **not changed**.
New ordinary source adapters statically reuse reviewed functions:

- `kernel.py`:040 `capture` and `group_metrics` bodies unchanged (AST equality
  regression);035 descendant/reuse checks;037 delegation lock. Runtime cgroup
  implementation configures8 PIDs directly rather than temporarily setting64.
- `supervision.py`:037 recorder evidence/process/boot validation and038 host
  evidence reader, policy, binding and16s/three-heartbeat proof. Producer hashes
  and `/proc` command-line checks still identify the **original** observer and
  original `research.host_supervision_038 serve`, not the new adapter.
- `cpu.py`:036 Linux topology/AVX/F16C parser, no CPUID/XGETBV or native probe.
- `safety.py`: preserves access **and default ACL** refusal without provisioning.
- `reuse-sources.json` pins original source hashes. New scope code pins include
  all research Python source, Windows scripts and this provenance record.

Fresh-process controller import and synthetic demonstration both confirm
`ctypes`/`_ctypes` absent. Full legacy regression imports its existing provisioning
modules as before; it is not a Stage A or target FFI qualification.

An existing reviewed040 plan is consumed only as immutable **configuration and
artifact provenance**, never as an approval/qualification/execution scope. Its
historical creation time does not grant authority. Current original code/tools,
boot/CPU, file pins and043 closure are checked; an old source STOP still refuses.
A new044 private job, host directory, nonce, code/profile/bundle hashes and1800s
plan window are created. No old approval or result is copied/accepted. This avoids
requiring the owner to run the old eager-ctypes preparer merely to prepare Stage A.
It does not renew an old native qualification or change any phase lifetime.

## Exact043 evidence reuse and target gaps

Owner-reported canonical043 closure digest:
`f54de0a03c968232e9c8a76f863cd1c2ed409b6dbd4b5840ff329fcd63ee6022`.
Owner reports56 files, no missing exports/modules, deferred imports unverified.
Private closure/bundle bytes are not available to Codex. Actual per-file hashes,
worker hash and libffi distribution version are **not guessed**.

`profile.source_profile` requires that exact canonical seal,56 files, original
043 source/bundle membership and bytes, all file pins/identities/ownership/ACLs,
all12 raw stage aliases, source evidence/Build3/ABI pins and no missing evidence.
`derive` resolves the new fixed worker's static imports passively, selects only
matching existing `/usr` files and their existing transitive loader dependencies,
reuses necessary canonical loader aliases, and rejects staged runtime/model or
extra dependencies. Original043 bundle/evidence remain unchanged. The new worker
and exact file mount/argv profile are separately hashed and qualified.

Deferred/dynamic imports in stdlib are reported, not declared complete. An extra
module/file outside the043 closure is `STAGE_A_EXTRA_OR_TARGET_FILE_REVIEW_REQUIRED`
or an import refusal. No broad directory mount, import-path expansion, installs,
fallback/retry or automatic mount additions. Harmless namespace success does not
prove ctypes/libffi will import or callbacks will work. Those are Stage A evidence.

Inherited bindings retained:

| Evidence | SHA256 |
| --- | --- |
| Original042 passive evidence | `3d8929aa64fae384f5f56e14bbca371a5c6c60817a1811ae2f6fe107c84ed558` |
| Build3 result | `bbd963f9a5ef02407a25003f2dfaebb6d56b64edd38ccfae707cb7bbfc8449a2` |
| libllama (excluded from child) | `e452a9e7d4095775d767c02bab54bb48ac30384ce093c68cf130d8473b5de40b` |
| Source-derived ABI manifest | `55d8174a15c16f0b2b2f9bb46734d3a92f41f46c9309789e9a9487fff55cebd1` |

No Build3 rebuild, model copy, native llama load, model/tokenizer/inference call or
market request occurs in this implementation task. All earlier dispatch paths
remain unchanged and disabled. No original recorder/AEP/ZUMERAVO changes.

## Authoritative source and executable-memory review

ABI remains derived from llama.cpp commit
[`0978a6e9022fb9bd6874b86154ee304e81929b9f`](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h),
tree `5e472b707005dec79feedd0942c3814fb88b9a6d`, as reviewed in042/043.
Source-derived LP64 model/context/batch/chain sizes80/168/56/1 remain predictions.

CPython v3.13.5 sources read for this assignment:

- [ctypes init L485](https://github.com/python/cpython/blob/v3.13.5/Lib/ctypes/__init__.py#L485): `pythonapi=PyDLL(None)`; lines517/520 CFUNCTYPE memmove/memset wrappers. Stage A system import inherently does native loader work, even without llama.
- [callbacks.c L361](https://github.com/python/cpython/blob/v3.13.5/Modules/_ctypes/callbacks.c#L361): calls `Py_ffi_closure_alloc`.
- [malloc_closure.c](https://github.com/python/cpython/blob/v3.13.5/Modules/_ctypes/malloc_closure.c): executable mmap fallback and libffi closure allocator path. Actual distribution/libffi configuration is not established by upstream text alone.

Callback executable memory may require mmap/memfd or backing-file behavior on the
actual system. FSIZE0,64 descriptors, existing mounts/syscall policy stay unchanged.
No file-backed workaround or executable-memory exemption is added. If allocation,
loader or filesystem behavior is refused, retain HOLD with sanitized category or
missing module name. No exception handler can establish safety after a native
segfault/abort; only parent deadline/exit/kill/reap/cgroup measurements can qualify
the bounded attempt. These real guarantees have not yet been measured on target.

## Limits, timing and result interpretation

Unchanged: qualification600s, approval/other receipts120s, plan1800s, heartbeat15s;
wall30s/CPU20s/3GiB/swap0/PIDs8/oneCPU/nice10/combined8KiB/headroom4GiB;
FSIZE0/NOFILE64/CORE0. Later context2048/batch64/generated64 unchanged, unused here.

Approval remains live throughout the run; FFI also continuously requires the
same-bound namespace receipt younger than600s. Namespace proof consumes16s and at
least three distinct host heartbeats. Review/SSH/supervision latency consumes the
120s approval and1800s plan windows. No automatic refresh/retry or relaxed expiry.
Stage A result does not authorize B/C/D; other receipt policy120s is unchanged.
If timing cannot be met, stop and request a separately reviewed scope, not retry.

Parent result PASS requires complete actual collection and cleanup, parsed child
proof, exact bindings and post-run integrity. A Python representation/layout PASS
never claims independent compiled C ABI, target model correctness, reasoning,
profitability or physical-host hardware stability. Windows supervision remains
bounded operational observation; hardware uncertainty remains unresolved.

## Owner commands — REVIEW MATERIAL ONLY, DO NOT RUN EXECUTION NOW

1. Review exact new draft head. Existing source plan/private043 evidence must be
   present; they are not in the repository. Set `BOSS_044_SOURCE_PLAN` to the
   actual preserved, reviewed040 `plan.json` (configuration provenance only).
   Do not manufacture a plan, alter old evidence or remove historical STOPs.

```sh
BOSS_044_SOURCE_PLAN='/actual/preserved/reviewed-040-scope/plan.json'
/usr/bin/python3 -B -m research.stage_a_044.controller status
/usr/bin/python3 -B -m unittest discover -s tests -p test_stage_a_044.py -v
/usr/bin/python3 -B -m research.stage_a_044.controller prepare \
  --parent-plan "$BOSS_044_SOURCE_PLAN" \
  --closure /home/tazmanked/boss-043-closure.json \
  --job /home/tazmanked/boss-runtime-044-attempt1 \
  --host-directory /home/tazmanked/boss-host-044-attempt1 \
  --review-ref OWNER_PASSIVE_044_REVIEW
```

This defaults to a read-only preview with writes0; no child, namespace or FFI.
If provenance/config is unavailable/incompatible, report that refusal before any
execution. After owner review, repeat the same prepare command with `--apply` to
create only new private plan/config/bundle paths. Existing output paths refuse.
This applied preparation is still passive: no subprocess, FFI import or cgroup.

Preparation prints TWO distinct digests:
`plan_sha256` (044 seal; use in044 execute) and `host_plan_sha256` (complete plan;
use with the unchanged038 Windows receiver). Do not interchange them.

2. Only after separate explicit owner authorization for bounded supervisors and
   harmless namespace qualification, use existing reviewed SSH/VM configuration,
   current delegated systemd-user scope and original foreground observer:

```sh
/usr/bin/python3 -B -m research.recorder_health_037 \
  --config /home/tazmanked/boss-runtime-044-attempt1/observer-config.json --seconds 600
```

```powershell
.\research\windows_038\HostSupervisor038.ps1 `
  -GuestRepo '/home/tazmanked/boss-trader-lab' `
  -GuestPlan '/home/tazmanked/boss-runtime-044-attempt1/plan.json' `
  -PlanSha256 'EXACT_PRINTED_HOST_PLAN_SHA256' `
  -VmUuid 'EXISTING_REVIEWED_VM_UUID' -Seconds 600
```

Reuse existing validated IdentityFile/KnownHosts options where needed. No key or
VM/network/service configuration changes. Original observer/receiver programs are
unchanged; their existing legacy dependencies are not the new Stage A worker.
If current systemd-user delegation/required controllers are absent, keep HOLD;
do not enable/install or substitute another cgroup. No workflow is used.

```sh
/usr/bin/python3 -B -m research.stage_a_044.controller approve \
  --plan /home/tazmanked/boss-runtime-044-attempt1/plan.json \
  --phase namespace --review-ref SEPARATE_OWNER_NAMESPACE_APPROVAL --authorize-phase
/usr/bin/python3 -B -m research.stage_a_044.controller execute \
  --plan /home/tazmanked/boss-runtime-044-attempt1/plan.json \
  --phase namespace --expected-plan-sha EXACT_PRINTED_PLAN_SHA256 --owner-execute
```

3. STOP and review actual namespace/cleanup evidence. Only after a **separate**
   owner Stage A approval, while plan/host/observer/qualification remain fresh:

```sh
/usr/bin/python3 -B -m research.stage_a_044.controller approve \
  --plan /home/tazmanked/boss-runtime-044-attempt1/plan.json \
  --phase ffi --review-ref SEPARATE_OWNER_STAGE_A_FFI_APPROVAL --authorize-phase
/usr/bin/python3 -B -m research.stage_a_044.controller execute \
  --plan /home/tazmanked/boss-runtime-044-attempt1/plan.json \
  --phase ffi --expected-plan-sha EXACT_PRINTED_PLAN_SHA256 --owner-execute
```

No model/llama path, arbitrary command or callback argument exists. Never substitute
old approval/receipt files. Any failure spends that phase; no automatic retry.
Inspect private `namespace-result.json`/`ffi-result.json`, immutable attempts and
`evidence/{namespace,ffi}.{stdout,stderr}`. Share sanitized summaries only.

## Offline evidence and remaining owner decision

`codex-044-results.json` records exact focused/full regression commands/results.
`codex-044-demo.json` is clearly synthetic: six pure-Python callback calls,
no ctypes/_ctypes imported, actual Stage A executions0, kernel measurements null.
Tests inject fake kernel metrics; they **do not verify target kernel/host behavior**.
Python3.13 full suite emitted existing sqlite3 unclosed-connection ResourceWarnings;
all tests pass. No inherited database/recorder change was made to silence them.

Outstanding: actual owner043 bytes/libffi closure, local passive preparation,
current independent recorder/authenticated Windows evidence, target file-only
namespace and actual kernel measurements, ctypes imports/deferred dependencies,
callback executable-memory/FSIZE0 behavior and real layout/callback result.
Compiled llama ABI and every later native/model phase remain separately blocked.
A missing archived config, changed boot/CPU/tools/source STOP or extra dependency
must be resolved by owner review, not automatic regeneration or old receipt reuse.

Smallest next decision: review this draft and authorize only local passive preview
against preserved evidence; return sanitized refusal/summary. No actual namespace
or Stage A execution until separate owner approval after that review.

Incremental Notion record updated through the Notion research-documentation skill:
[BOSS Trader development record](https://www.notion.so/4275ea56f72481959c05ff7b348a73fc).
GitHub remains source of truth. STOP FOR OWNER AND BOSS AI REVIEW.
