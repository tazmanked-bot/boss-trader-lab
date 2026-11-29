# BOSS-TRADER-CODEX-043 — isolated ctypes bridge, offline implementation

Owner/BOSS AI review only. Native FFI qualification, library loading, model loading,
tokenization, inference, AEP Gate B: **HOLD**. BUY AUTHORIZATION: **NONE**. NT$0.

## Delivery and evidence boundary

Issue [81](https://github.com/tazmanked-bot/boss-trader-lab/issues/81), read in full,
including its owner authorization and private-evidence summary. Stacked baseline:
PR80 `d588a9f06c13e3ba482e1148364c01a752175333`. All changes are added files;
existing implementations, HTTP/SSE fallback, recorder, strategies and prior PRs
are unchanged. No target libraries or ctypes/_ctypes were imported for this work.

This delivers concrete ctypes-style declarations, signatures, by-value structs,
writable buffers, callbacks, ownership and cleanup code, exercised through pure
Python doubles. It does **not** deliver or claim an authorized native executor.
Every native CLI/loader/child entry unconditionally refuses before reading input
or importing ctypes. Exact-type facade gating also prevents the bridge accepting
real ctypes under this authorization. These gates are deliberately not configurable.
A future reviewed change must connect genuine parent-controlled dispatch and
qualified namespace/receipt production; synthetic ledger outputs grant no authority.

## Source evidence

Pinned llama.cpp revision `0978a6e9022fb9bd6874b86154ee304e81929b9f`, tree
`5e472b707005dec79feedd0942c3814fb88b9a6d`:

| Source | Finding used |
| --- | --- |
| [include/llama.h](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h) | Exact042 struct fields, callback and function signatures; model/context/batch/chain source-derived layouts. |
| [src/llama-batch.cpp](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/src/llama-batch.cpp) | batch_get_one borrows token storage; no batch allocator/free pairing for this path. |
| [src/llama-context.cpp](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/src/llama-context.cpp#L609) | Context destructor synchronizes outstanding work; retain token arrays/callbacks through successful context destruction. |
| [src/llama-sampler.cpp](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/src/llama-sampler.cpp#L896) | sampler_sample accepts selected token internally; no second accept. Chain owns attached samplers. |
| [src/llama.cpp](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/src/llama.cpp) and [backend registry](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/src/ggml-backend-reg.cpp) | Check single CPU registry before backend initialization, avoiding an empty-registry loader-discovery path. |
| [CPython v3.13.5 ctypes](https://github.com/python/cpython/blob/v3.13.5/Lib/ctypes/__init__.py#L485) | Import creates pythonapi=PyDLL(None); memmove/memset CFUNCTYPE wrappers follow. Thus even phase1 is genuine FFI/loader/trampoline activity, not a passive import. Upstream reference is not owner-distribution byte proof. |

ABI canonical manifest SHA256 remains
`55d8174a15c16f0b2b2f9bb46734d3a92f41f46c9309789e9a9487fff55cebd1`.
No discrepancy requiring a change to042 definitions was found. Expected LP64
model/context/batch/chain sizes are 80/168/56/1 bytes. These are source-derived,
not measured C compiler layouts. A Python sizeof/offset check and default-struct
probe do not independently establish compiled C layout or ABI safety.

## Implementation

- `research/ffi_043/types.py`: no generated declaration execution; fixed callback,
  pointer and Structure definitions; sizes/alignment/every offset checked; exact
  symbol catalog, argtypes/restype bindings; real facade refused.
- `bridge.py`: actual marshalling into structs/int32 arrays/writable char arrays;
  signed/unsigned/bool/finite float32 bounds, NULL-only opaque struct pointers;
  capacity checks before copying results; fixed prompt, model path and grammar.
  Allocation and chain ownership transfer recorded before post-call STOP checks.
  Callback exceptions become safe progress-false/abort-true failures. Strong
  references retain all borrowed buffers/callbacks until native frees complete.
  Failed context/sampler cleanup retains model/backend/backing and marks poisoned;
  only a qualified parent kill/reap/cgroup-empty proof could resolve native failure.
- `lifecycle.py`: same042 strict bounds, vocab-only and fresh full-model separation,
  compact grammar/schema, direct sampling/EOG accounting and no retries. Tests run
  this lifecycle through the marshalling bridge, rather than call FakeABI directly.
- `closure.py`: passive extraction requires exact owner evidence and Build3 result
  SHA, rehashes138 candidate/9 stage files, validates12 aliases and current source,
  resolves selected modules/ELF NEEDED/PT_INTERP and unique export providers, hashes
  every selected dependency, detects debug section presence, creates deterministic
  ZIP_STORED worker bundle and sealed explicit-file mount manifest. No broad host
  directory mounts, target imports, subprocess or network. Empty package .py files
  are valid; symlinks/unsafe ownership/modes/ACL uncertainty and drift refuse.
- `namespace.py`: nonexecuting file-only namespace argv proposal, unshare-all,
  cleared environment, fixed isolated interpreter `-I -S -B`, no site/user imports,
  private writable job tmp/home. Each phase has a separately bound mount profile.
- `control.py`, `phases.py`, `child.py`: immutable phase policy and persistent
  **TEST-ONLY** one-shot ledger, exact argv/profile/code/ABI/artifact/model/boot/CPU/
  observer binding; expiry, STOP, resource/error/cleanup refusal. No synthetic
  receipt can grant native authority. Existing040 validators are referenced only
  behind the unconditional native HOLD; no supervisor model load.
- `synthetic.py`: owned pure-Python facade/functions, no executable trampolines or
  CDLL; deterministic fake tokens clearly labeled synthetic.

## Closure evidence gaps

Owner-local evidence raw SHA:
`3d8929aa64fae384f5f56e14bbca371a5c6c60817a1811ae2f6fe107c84ed558`.
Build3 result SHA:
`bbd963f9a5ef02407a25003f2dfaebb6d56b64edd38ccfae707cb7bbfc8449a2`.
libllama SHA:
`e452a9e7d4095775d767c02bab54bb48ac30384ce093c68cf130d8473b5de40b`.
Model SHA:
`6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`.
These values are owner-reported in Issue81; their private bytes are unavailable in
cloud. No actual libffi hash/target closure is invented here. Existing042 passive
parser is reused only after exact helper SHA verification.

Static import traversal resolves top-level and fixed worker imports, records
function-local/deferred/dynamic import sites, and prunes definite Linux/posix
branches. Unknown branches remain conservative. It is a **proposal**, not complete
executed import proof. Target namespace must separately show missing imports,
libffi/transitive resolution, loader search behavior, callback executable-memory
requirements and no file creation under unchanged FSIZE0. No permissive syscall,
mount or resource changes are made. Debug sections are listed if present; no DWARF
layout is claimed from presence alone. Dynamic loader behavior and C abort/segfault
cannot be verified by Python exception handling or these synthetic tests.

## Four future stages — all execution HOLD

| Stage | Allowed | Explicitly excluded / proof limit |
| --- | --- | --- |
| ffi | Exact Python declarations, primitive/field/size/alignment checks, callback roundtrip | No libllama/model. Importing ctypes itself uses CPython native loader/trampolines. Does not measure compiled llama C ABI. |
| library | Exact bound exports, CPU registry/device queries, model/context/chain default-by-value probes, backend init/free | No model load, tokenizer, context/decode/sampling. Default probes only consistency evidence. |
| vocabulary | Fresh vocab-only model, metadata/vocab/tokenizer, cleanup | No context/decode/sampler; no response. Actual IDs/counts need genuine future measurement. |
| response | Separate fresh full model/context, bounded prompt/decode/grammar/greedy sampling/EOG, strict compact JSON | No trading data/tools/authority or retries. Requires same-bound genuine prior receipts. |

Fixed symbol sets are executable constants in `phases.py`; typed bindings alone
are not permission to call. Native bodies remain inaccessible. A fatal signal
requires qualified parent deadline/kill/reap/cgroup-empty handling, not `finally`.

Unchanged policy: qualification600s, approval/other receipt120s, plan1800s,
heartbeat15s, wall30s/CPU20s/3GiB/swap0/PIDs8/oneCPU/nice10/combined8KiB/headroom4GiB,
context2048/batch64/output64. A later stage is valid only while every required
receipt and supervision binding remains fresh; the600s FFI window does not extend
other120s receipts. Approval/review latency and cold model load may exhaust these
windows/30s wall. No renewal/retry/limit relaxation is implemented. Changed
file/mount profiles require new profile-specific namespace qualification.

## Owner-local passive validation — smallest next action

After reviewing the draft, use a clean exact checkout and **new output names**:

```sh
python -B -m unittest discover -s tests -p test_ffi_bridge_043.py -v
python -B -m research.ffi_043.control status
python -B -m research.ffi_043.control demo
/usr/bin/python3 -I -S -B research/ffi_043/closure.py \
  --evidence /home/tazmanked/boss-042-passive-evidence.json \
  --build-result /home/tazmanked/boss-runtime-037/attempt-038-build3/result.json \
  --stage /home/tazmanked/boss-runtime-037/attempt-038-build3/stage \
  --output /home/tazmanked/boss-043-closure.json \
  --bundle-output /home/tazmanked/boss-043-worker.pyz
```

The two Build3 paths must match the actual preserved installation; if they differ,
substitute its existing result/stage paths without changing hash pins. Outputs are
exclusive0600; no overwrite. This only reads existing source/artifacts and writes
new evidence/bundle. It neither imports ctypes nor executes Build3. Return the
sanitized summary/missing/deferred dependency findings for review; keep private
path/file details private. If it refuses, preserve the refusal; do not install,
rebuild, alter old inventory, relax validation, or activate a native stage.

Future command interface, **review material only** (currently always returns HOLD
before opening these paths; not instructions to run qualification now):

```sh
python -B -m research.ffi_043.control qualify-ffi --scope NEW_SCOPE --approval PHASE1_APPROVAL
python -B -m research.ffi_043.control qualify-library --scope NEW_SCOPE --approval PHASE2_APPROVAL
python -B -m research.ffi_043.control vocabulary --scope NEW_SCOPE --approval PHASE3_APPROVAL
python -B -m research.ffi_043.control response --scope NEW_SCOPE --approval PHASE4_APPROVAL
```

Each approval must eventually be genuinely produced for that exact phase, new
scope/job/host binding and qualified file profile. Old scopes are expired/spent.
The current test-only ledger is not an approval producer. Real parent/child
activation, native callback/ABI proof, target containment measurements, owner-host
uncertainty, model performance and authentic token/EOG/JSON evidence remain HOLD.
Minimum next owner decision: review code and authorize only the passive extraction;
then review its result before any separately authorized phase1 implementation or
execution. No rebuild is needed or authorized.

## Verification

See `codex-043-results.json` and `codex-043-demo.json` alongside this report for
exact offline commands/results and demonstration. Synthetic IDs10/11/12 and
20/21/99, counts and response are invented fixture values, never market/model
outputs. Tests cover wrong layouts/catalogs/by-value returns, int/bool/float32
conversion, capacities/negative sizes/UTF8/EOG, callbacks, borrowed lifetimes,
allocation/ownership STOP races, cleanup failure, evidence/hash/alias/dependency
and bundle drift, exact namespace profiles, replay/forgery/expiry and injected
fatal-exit/resource/cleanup refusals. Kernel/native/desktop qualification was not run.

STOP FOR OWNER AND BOSS AI REVIEW. No workflow dispatch, merge or deployment.

Python3.13 full regression emitted ResourceWarnings for unclosed sqlite3 database
connections in the existing regression coverage. No test failed; these warnings
are disclosed and no inherited recorder/database files were changed.
