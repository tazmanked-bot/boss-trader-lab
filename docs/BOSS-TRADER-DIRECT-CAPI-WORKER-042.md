# BOSS-TRADER-DIRECT-CAPI-WORKER-042

2026-11-29 Asia/Taipei. Issue #79. Offline implementation and source research delivered; native loading, tokenization and inference HOLD. NT$0; AEP Gate B HOLD; BUY AUTHORIZATION NONE. STOP FOR OWNER AND BOSS AI REVIEW.

Baseline: Draft PR #78 at `c90fabaf286fb4b42169153a1a79671836cc684d`, tree `4fc8f6c978f0a0569a89d0fb978da90687fb3ae3`. New stacked work only. #78/#76/#74/#72/#70 and their branches remain unchanged, draft/unmerged. README/SECURITY reviewed; baseline has no AGENTS.md. All inherited implementation/instruction files are unchanged;041 HTTP work remains available as fallback.

## Outcome

Implemented a source-pinned symbolic ABI manifest and review-only ctypes declaration generator; a working pure-Python fake C API lifecycle worker; a standalone passive system-Python/export/dependency inspector; and a fresh040-plan-bound disabled native-worker contract. No ctypes/_ctypes import occurs in the new worker/demo/diagnostic path. Native loading refuses before any such import. No CDLL/dlopen, compilation, model/tokenizer/inference/smoke execution or listener was performed.

This is an isolated-worker **design and fake-ABI implementation**, not an activated ctypes bridge. The declaration factory is rendered and AST-checked, never executed. There is no native buffer-marshalling/loader/dispatch layer admitted by this PR. All proposed Python/FFI mounts, imports, callback trampolines and native entry behavior need separate review/qualification. The exact target calling ABI and Python import/loader closure remain HOLD.

## Evidence classification

| Evidence | Supported finding | Limit |
|---|---|---|
| Owner Issue79 inventory | Existing CLI+eight named libraries,12 aliases,five system files,eleven loader destinations; no server/tokenizer executable | Historical owner observation, not reproduced on target by Codex |
| `libllama.so.0.8.0` | Owner SHA256 `e452a9e7d4095775d767c02bab54bb48ac30384ce093c68cf130d8473b5de40b`, GLOBAL defined function exports reported | Symbol presence is not callable ABI/layout proof |
| Source | Commit `0978a6e9022fb9bd6874b86154ee304e81929b9f`, tree `5e472b707005dec79feedd0942c3814fb88b9a6d` | Exact source-derived declarations; compiled target layouts not independently measured |
| Fake worker | Token IDs and sampled pieces supplied by pure Python; cleanup/grammar/sampling/bounds tests | No actual Qwen result, native crash, kernel containment or numerical-quality evidence |
| Cloud passive check | System Python3.13.5,138 candidate files; `_ctypes` file located, builtin `_struct`/`_json`/math recognized; ctypes_imported=false,model_library_loaded=false | Cloud filesystem evidence only; not owner-target import compatibility or a qualified closure |
| Target Python3.13/libffi | Owner command below provided, no ctypes import required | Still UNVERIFIED; no inference from prior AEP failure |

Owner-reported stage libraries: libllama.so.0.8.0,libllama-server-impl.so,libllama-cli-impl.so,libllama-common.so.0.8.0,libggml.so.0.28.0,libggml-cpu.so.0.28.0,libggml-base.so.0.28.0,libmtmd.so.0.8.0. Existing Build3 result SHA `bbd963f9a5ef02407a25003f2dfaebb6d56b64edd38ccfae707cb7bbfc8449a2` and private model SHA `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e` remain unchanged. Prior version smoke proves startup only. All historical scopes/approvals remain consumed/expired; no reuse or renewal.

## Exact source and ABI derivation

Primary reviewed blobs:

| Pinned path | Git blob SHA |
|---|---|
| include/llama.h | 3877b69e2d1e8559e4614ba61a7dcc0e4dc2343e |
| ggml/include/ggml.h | 3ed4181408fbc6d409a470e1a8ee9b4db379daea |
| ggml/include/ggml-backend.h | afb86338aac80da7c663b23bb5faf585f61a46b8 |
| src/llama.cpp | e3699ea1d534221ff9b4594ad89fae1097fef933 |
| src/llama-context.cpp | 0cd795a5690b31b55834f0e7ab3b4e7e3bf3fd7c |
| src/llama-sampler.cpp | 9004efa20df704e17e92f96df6c6b27fda4b8f2f |
| ggml/src/ggml-backend-reg.cpp | 4e9681c9f5c3ef1b1c7e849af7d070dc2833e96c |

The complete ordered field/types, offsets/padding and function argument/return declarations are in `research/abi_042/source-abi.json`, generated from reviewed definitions in `definitions.py`. That file is a checked source-derived snapshot, not a target measurement.

Conditional profile: x86-64 SysV LP64, pointer/size_t8, int32/uint32/int-enum/float4, C/C++bool1, natural alignment, no `_pack_`, four-byte enums and no short-enum ABI. `ctypes.c_int32/c_uint32/c_int/c_float/c_bool/c_size_t/c_void_p` and typed buffer pointers correspond to that profile. Opaque/const struct and backend pointers are represented as pointer-sized fields; unused overrides/sampler arrays are NULL and never dereferenced. The pointee's unknown internal layout is not guessed. Function pointers use cdecl `CFUNCTYPE`, not Windows stdcall. No assumption is labeled empirically measured merely because arithmetic or fake tests pass.

| Structure | Predicted size/alignment | Critical offsets |
|---|---|---|
| llama_model_params | 80/8 | devices0,tensor_buft_overrides8,n_gpu_layers16,split20,load24,lazy28,main_gpu32,tensor_split40,progress48,user56,kv_overrides64,booleans72–77;2 tail padding |
| llama_context_params | 168/8 | initial7 uint32 fields0–24,threads28/32,enums36–52,floats56–76,yarn_orig80,defrag84,eval88,user96,type_k104,type_v108,moe_cache112,abort120,data128,booleans136–141,2 padding,samplers144,n_samplers152,ctx_other160 |
| llama_batch | 56/8 | n_tokens0,4 padding,token8,embd16,pos24,n_seq_id32,seq_id40,logits48 |
| sampler_chain_params | 1/1 | no_perf bool0 |
| sampler_seq_config | 16/8 | seq_id0,4 padding,sampler8 |
| model_tensor_buft_override | 16/8 | pattern0,buffer-type pointer8 |

Model/context structs and batch exceed16 bytes under this profile and require proper SysV aggregate/by-value handling, including hidden structure-return conventions; do not declare them as pointer/integer returns. The generated factory assigns concrete Structure restypes/argtypes and checks primitive sizes, structure sizes/alignments and every field offset before binding symbols. These checks would validate Python's representation only; they still would not independently measure the compiled library's C layout. Chain parameters also pass/return by value as their own1-byte Structure. No C layout probe was compiled, nor were ctypes layout calls executed.

Source anchors, all at the pinned commit:

- [llama.h:68](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L68): llama_pos/token/seq_id are int32_t. [line265](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L265) defines batch; [line321](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L321) model params; [line367](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L367) context params; line466 chain params. These are not older headers with use_mmap/use_mlock bool fields.
- [llama.h:208](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L208) load-mode enum: MMAP1, no mlock; lazyOFF0 at line220. CPU0/context-default0, flash-disabled0 and other enums are pinned in the manifest/code. The intended worker uses native defaults first, then explicit CPU/context/batch/thread overrides; no backend sampling chain is attached to context.
- [llama.h:247](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L247): progress callback `bool(float,void*)`, true continues/false aborts. [ggml.h:729](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/include/ggml.h#L729): abort callback `bool(void*)`, true aborts. [ggml-backend.h:333](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/include/ggml-backend.h#L333): eval callback `bool(tensor*,bool,void*)`; unused NULL. Backend device/buffer types are opaque pointers at lines24–30.
- [llama.h:485](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L485) defaults return structs by value; [line526](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L526) model load takes params by value; context creation/free at lines552–563. [llama-context.cpp:4214](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/src/llama-context.cpp#L4214) contains exact defaults.
- [llama.cpp:344](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/src/llama.cpp#L344) applies vocab_only; [line363](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/src/llama.cpp#L363) returns before tensor loading. This still parses metadata/vocabulary and is real native model activity requiring its own approval; n_predict0 is not an alternative tokenizer-only phase.
- [llama.h:1279](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L1279): tokenize returns count or negative required capacity/INT32_MIN overflow; [line1293](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L1293): piece writes non-NUL-terminated bytes. [llama-vocab.cpp:4096](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/src/llama-vocab.cpp#L4096) returns negative piece capacity; lines4934/4945 expose the public wrappers.
- [llama.h:966](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L966) batch_get_one borrows token arrays; init/free allocate/free a different ownership path. [llama-batch.cpp:1108](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/src/llama-batch.cpp#L1108) confirms only token/n_tokens are set. Borrowed batches must never be batch_free'd. Real native wrappers must retain backing arrays until synchronization/context cleanup, not rely on fake synchronous timing.
- [llama.h:994](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L994): decode0 success,1 no KV slot,2 aborted,-1 invalid input,<−1 fatal. Every nonzero is a refusal here; no retry, context expansion or reuse of partially processed state.
- [llama.h:1449](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L1449) chain owns added samplers; [line1640](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L1640) sample already accepts. [llama-sampler.cpp:896](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/src/llama-sampler.cpp#L896) implements automatic accept, including backend-sampled path; line724 frees owned chain children. No extra accept or double free is allowed.
- [llama.h:1531](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L1531) initializes grammar from GBNF/root; [grammars/README.md](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/grammars/README.md) documents literal strings. The fixed grammar permits one canonical serialization of the unchanged compact schema, then EOS; it is a stricter schema subset, not a general JSON-schema compiler or a changed analyst formula.

## Backend-discovery hazard and additional passive symbols

[llama.cpp:122](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/src/llama.cpp#L122) calls ggml_backend_load_all when registry count is zero. Avoid unconditional initialization followed by uncontrolled discovery. Build3's reviewed recipe has GGML_BACKEND_DL=OFF,CPU=ON and GPU backends OFF; [ggml-backend-reg.cpp:172](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/src/ggml-backend-reg.cpp#L172) registers the compiled CPU backend. This supports a CPU-only precheck proposal, not proof of actual exported query symbols.

Additional passive export evidence requested, only nine names:

- ggml_backend_reg_count,ggml_backend_reg_get,ggml_backend_reg_name
- ggml_backend_dev_count,ggml_backend_dev_get,ggml_backend_dev_type
- llama_n_ctx,llama_n_batch,llama_n_ubatch

The fake worker refuses before backend_init unless exactly one CPU registry and only CPU devices are observed; actual context queries must match2048/64/64. No backend_load/load_all API is bound or called. The passive tool searches actual defined GLOBAL/default-visibility FUNC symbols across staged files and reports missing requirements. It does not assume which DSO exports them or invoke readelf/ldd.

## Implemented lifecycle, safety and limitations

`run_fake` accepts only the exact project-owned FakeABI class. Tokenization uses vocab_only=true,CPU0,MMAP mode,lazyOFF; no context/decode/sampler/piece call occurs. Input is the same fixed041 prompt, UTF-8 byte length explicit, add_special/parse_special=true. Capacity starts64; a single bounded negative-size negotiation may allocate the exact required count≤1984, with INT32_MIN/zero/repeated-negative/oversized/type errors refused. This is bounded API buffer negotiation, not operational retry. IDs must be integer values inside actual reported vocabulary bounds; no text-byte estimate.

Inference is a separate fresh full-model/context path with IDs/model/ABI/prompt consistency against the prior tokenizer result. Context2048,batch/ubatch64,one thread,CPU-only offload disabled,backend samplers NULL. Prefill is split into≤64 borrowed-token batches. Grammar sampler precedes greedy in one owning chain. Sampling automatically accepts; count includes every sampled ID, including EOG. A token cap without EOG refuses even if text happens to parse. EOG is not sent to token_to_piece or decode. Non-EOG byte pieces may span UTF-8 characters; concatenate bytes before strict UTF-8/JSON validation. Duplicates, extra/wrong authority fields, bad IDs/returns and malformed JSON refuse. Both tokenizer receipt and inference output/diagnostics are bounded before publication by8192 bytes; the parent remains authoritative for all actual stdout/stderr.

Progress and abort callbacks retain strong references through model/context cleanup and convert callback errors into the correct boolean cancellation polarity. They do not guarantee all model-load/tokenizer operations are interruptible. The hard parent wall/CPU/watchdog/cgroup kill remains essential. Cleanup frees unattached sampler, owning chain,context,model,backend in order; errors cannot return PASS. Callback references/backing memory must outlive native use. SIGSEGV/assert/abort cannot be made safe by Python try/except; only a separately qualified parent process can detect exit/signal,kill descendants and prove empty cgroup. Tests inject a signal-exit receipt; no actual native crash was caused.

The new contract binds source/header-derived ABI digest, exact libllama/model/artifact/loader/code hashes,parent plan/boot,prompt/grammar and phase. Both native argv values are null; no real approval is issued. Fresh model-phase namespace/loader qualification must bind the actual Python/FFI additions. Reuse040 single-executor,continuous host/observer/STOP/CPU/boot/file integrity/headroom checks, exact argv and consumed-attempt ledgers; do not accept an old smoke/HTTP namespace receipt as proof of the new Python namespace. Separate one-shot vocab-only and inference approvals are mandatory future gates.

Unchanged limits: qualification600s,approval/other receipts120s,plan1800s,heartbeatTTL15s; wall30s/CPU20s/memory3GiB/swap0/PIDs8/one CPU/nice10/combined output8KiB/current availableRAM≥4GiB; context2048,batch64,generated64. No retries, limit increase, new native mount/process/syscall or runtime activation was introduced. Physical host uncertainty persists.

Cold vocabulary/full-model load, actual ctypes/libffi compatibility, native C layouts/struct returns,64-token grammar completion, thread counts, resource headroom and model latency remain unmeasured. All fake results are marked FAKE_ABI_ONLY_NOT_NATIVE; model_loaded=false/native_execution_count0. These tests establish no AI quality, numerical correctness, market performance or trading authority.

## Passive Python/loader inventory

Standalone `passive.py` uses only normal standard-library file inspection; it does not import this repository's older ctypes-using provisioner or import ctypes/_ctypes/libffi/libllama. PathFinder discovers extensions without executing them; builtins are recognized without importing a DSO. ELF64/AMD64 segments,offsets,strings,dynsym and defined-function metadata are bounded and parsed as bytes. It hashes interpreter/candidate extension/stdlib files and resolves explicit conventional Debian dependency files/aliases. Root ownership follows the existing namespace-root/current-UID policy; unsafe ownership or writable paths refuse.

Candidate coverage is deliberately labeled incomplete: the full source worker import/bundle/stdlib extension/loader closure and every alias still require review. No directory-wide mount is approved. A future isolated worker should use pinned exact canonical interpreter/stdlib/module files or a reviewed immutable code bundle; an arbitrary host module search path is not acceptable. Do not assume package-mode host imports will work under `-I -S` in a minimal namespace. _ctypes/libffi callbacks may require executable trampoline mappings, memfd/file-backed artifacts or filesystem behavior; these are proposals to inspect/qualify, never silent relaxation of FSIZE0,mount or syscall policy.

The cloud diagnostic found Python3.13.5 metadata and138 candidate files without ctypes import. This does not establish the owner's system Python, nor transfer an AEP failure/success to it. `source-abi.json` is source-derived and the diagnostic does not measure compiled C structure layouts. Existing035/037 ELF/security admission remains unchanged; the new passive inspector is evidence collection, not a replacement admission validator.

## Verification

```sh
python -B -m unittest discover -s tests -p test_direct_capi_042.py -v
# 49 PASS,0.167s
python -B -m unittest discover -s tests -v
# Python3.12.14:1037 PASS,22.652s
/usr/bin/python3 -B -m unittest discover -s tests -v
# Python3.13.5:1037 PASS,21.082s
node tests/test_paper_029.cjs
# 26 PASS
node tests/test_restore_030.cjs
# 14 PASS
node tests/test_market_031.cjs
# 8 controlled groups PASS
python -B -m research.direct_capi_042 demo
# FAKE_C_API_LIFECYCLE_PASS; three synthetic sampled IDs including EOG;
# explicit accept calls0; borrowed batch free calls0; native executions0
/usr/bin/python3 -I -S -B research/abi_042/passive.py
# Cloud PASSIVE_CPYTHON_AND_EXPORT_INVENTORY;138 candidates;
# ctypes_imported=false; model_library_loaded=false; closure/ABI HOLD
```

Ten inherited SQLite ResourceWarnings remain unsuppressed on Python3.13. Tests cover exact manifest/layout/signatures, declaration syntax without execution, ABI drift, callback polarity, native-load refusal, NULL/invalid returns,vocabulary/capacity bounds,nonzero decode,EOG64 versus limit,UTF-8/JSON,batch ownership,unattached sampler cleanup,output budgets,expired plan/STOP/binding/approval replay through existing synthetic guards,passive malformed ELF metadata and no-overwrite evidence. Fresh-process tests confirm the new demo imports neither ctypes nor _ctypes. Existing full regressions continue to cover kernel-resource supervision paths; no new native kernel qualification is claimed.

## Minimal owner-local commands after review

Use the new reviewed checkout. No rebuild/install, native smoke, model loading, ctypes import or full1037-test desktop rerun is requested:

```sh
git rev-parse HEAD
/usr/bin/python3 -B -m unittest discover -s tests -p test_direct_capi_042.py -v
/usr/bin/python3 -B -m research.direct_capi_042 demo
/usr/bin/python3 -I -S -B research/abi_042/passive.py \
  --stage /home/tazmanked/boss-runtime-037/attempt-038-build3/stage \
  --output /home/tazmanked/boss-042-passive-evidence.json
```

Output must be new;0600 and exclusive creation preserve prior records. Keep the full inventory private. Return only system Python version,_ctypes/builtin candidate status,required missing exports,loader file/alias summary and evidence SHA or exact refusal. The detailed file contains hashes/pins for review; it grants no native admission. No readelf/ldd subprocess, ctypes import or target library call is made. If paths/dependencies are unavailable or unsafe, retain HOLD; do not change system/model/recorder permissions or install a remedy.

Optional offline ABI review commands:

```sh
/usr/bin/python3 -B -m research.direct_capi_042 abi
/usr/bin/python3 -B -m research.direct_capi_042 declarations
```

The latter prints review-only declaration source; **do not execute it** under current authorization. There is no native-load command. Do not restart/resume old supervision or reuse historical namespace/smoke/approval evidence. A contract command can inspect only a separately reviewed fresh040 parent plan and still returns HOLD; it cannot create a native phase.

## Remaining blockers and owner decisions

1. Collect the passive target Python/_ctypes/libffi/import candidates and nine additional exports, with original files unchanged. This is the smallest safe next action after code review.
2. Review the conditional ABI against exact compiled target evidence. DWARF/layout evidence, if already present, may help passively; no C probe is authorized. Absent evidence, keep HOLD or separately review a bounded declaration-only Python/libffi qualification. That would still not prove compiled library C layout or authorize loading a model.
3. Close/pin the exact child code/interpreter/stdlib extension/dependency/alias profile and callback executable-memory behavior; qualify the changed namespace, resource accounting, fatal-exit handling and continuous host/recorder supervision. No broad directory mounts, generic loader or parent-process model load.
4. Only after those gates, obtain a new explicit one-shot vocab-only model/tokenization authorization. Actual inference requires another independently approved fresh phase, real tokenization consistency,actual sampled/EOG/JSON and kernel resource/cleanup evidence. No native commands are authorized by this report.

Recommendation: prioritize existing libllama C API reuse without recompilation, collect the narrow passive gaps, and retain native HOLD. No actual native library/model/tokenizer/inference/smoke, upstream build/C compilation, package/model download/install, listener/live market request, system/source/model/recorder/AEP/strategy/ZUMERAVO modification, workflow dispatch,deployment,merge or expenditure occurred. STOP FOR OWNER AND BOSS AI REVIEW.
