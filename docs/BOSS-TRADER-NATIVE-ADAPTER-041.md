# BOSS-TRADER-NATIVE-ADAPTER-041

2026-11-29 Asia/Taipei. Issue #77. Research and offline controlled implementation complete within the supported boundary; native integration, tokenization and genuine inference HOLD. NT$0. STOP FOR OWNER AND BOSS AI REVIEW.

Baseline: Draft PR #76 at `995f48c90849895330daf94c629d2c2ff65a0186`, tree `b60021840be5693b5adf9b2024681f3adaa8f4e0`. New stacked branch/PR only; #76/#74/#72/#70 unchanged, draft/unmerged. README/SECURITY reviewed; no AGENTS.md exists in the baseline tree. All inherited files and safeguards are unchanged.

## What is working

`research/native_protocol_041.py` implements fixed source-anchored `/tokenize` and native `/completion` request bodies, strict token-ID response validation and incremental bounded native SSE decoding. It validates source counters and completion/stop semantics without estimating tokens from bytes or chunks. It opens no socket, loads no native library and launches no process.

`research/native_adapter_041.py` provides passive Build3 inventory through the existing039 inspector, a fresh040-plan-bound adapter contract, a read-only admission-context check, one-shot synthetic phase tests and an executable offline demo. It cannot issue native authorization or execute native code. `execute_native()` always refuses; no native execute CLI exists. This is a working offline protocol/accounting adapter, not a completed native launcher or a genuine AI response.

The actual Build3 stage and eight library filenames/exports are not accessible in this cloud. No guessed server executable, library filename, C++ symbol or fabricated native receipt is used. The owner-local inventory command below produces actual file hashes/NEEDED/SONAME/interpreter/alias/loader metadata when run there; it does not run `ldd`, `--help`, `--version` or a model. Current target inventory/export verification remains HOLD.

## Verified evidence and limits

| Evidence | Exact reference | Finding |
|---|---|---|
| Baseline | PR76 head995f48c90849895330daf94c629d2c2ff65a0186 | Verified before editing; no previous branch modified |
| Owner actual namespace/smoke | [Issue #77](https://github.com/tazmanked-bot/boss-trader-lab/issues/77) | Historical owner observations, not Codex reproduced |
| Build3 source | Commit `0978a6e9022fb9bd6874b86154ee304e81929b9f`, tree `5e472b707005dec79feedd0942c3814fb88b9a6d` | Exact reviewed source; local attestation is not independent reproducibility |
| Build3 CLI | SHA256 `63c11f7f5d32d341e8cfd20e915f8d1f50fe88181f094b55015b7c74d1e1952e` | Owner verified; stage remains read-only and unrecompiled |
| Model | Private `boss-models-039/qwen2.5-1.5b-instruct-q4_k_m.gguf`, SHA256 `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e` | Owner's prior private0400 copy retained; no model load |
| New tests | `tests/test_native_adapter_041.py` | 53 PASS; synthetic byte fixtures and injected context/cleanup only |
| Demo | `docs/evidence/native-adapter-041-synthetic.json` | Synthetic prompt-count3/generated-count3, two text chunks, EOS counter distinct from chunk count; native executions0; not Qwen measurements |
| Real target protocol/ABI | Not available | UNVERIFIED; future native authorization remains HOLD |

Owner-reported attempt2: plan `e603634fe581a2e6c600a395a7c329855542cec1d73f5c4eb1e8e2129af00c15`; namespace start1795932157.144148, five heartbeats/16s, file-only RO/PID/net/credential checks and cleanup PASS. Smoke approval `8ee1d02f04ff5557a1e0b9c77b8cf9a406ea9fd3511035ab42f67303b5b5d666`; smoke start1795932242.411073, argv digest `0e5a45665d3ff6e04b4a27724ab34bf4c75afaac6be1b910a84bf10c180a2002`, exit0, wall0.054554972s, CPU0.019838s, peak2,441,216 bytes, stdout0/stderr84 bytes, stderr SHA `9ae7ea0c537b1d1060f2b274a4cd10c33515666a1151085935a359abcb8c167a`. Reported version is0.8.0-dev/build0/commit unknown, GNU14.2.0/Linux x86_64. This proves startup only, not source provenance from version text, model loading, token counts, numerical correctness or host hardware stability. Temporary supervision was requested stopped; actual termination is UNVERIFIED here. Preserve all consumed/expired records and do not reuse attempt2.

## Pinned authoritative source evidence

All links below refer to the exact pinned commit, not moving documentation:

- [tools/cli/CMakeLists.txt:1](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/cli/CMakeLists.txt#L1): CLI implementation links `llama-server-impl` and `llama-common`. [tools/server/CMakeLists.txt:1](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/CMakeLists.txt#L1) defines static server-context, shared-capable server implementation and a distinct `llama-server` executable target. Building `llama-cli` does not establish the server executable was built/staged.
- Existing repository `controlled_build_037.stage()` copies only `llama-cli` and `.so` candidates; `portable_runtime_036.commands()` builds only target `llama-cli`. The reported nine regular files mean CLI plus eight libraries in the reviewed producer profile. Their actual names/exports still require the passive target inventory; source target names are not a binary inventory.
- [tools/cli/cli-server.h:35](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/cli/cli-server.h#L35): the CLI selects a free port and starts a C++ server thread; line59 uses127.0.0.1. [cli-context.cpp:483](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/cli/cli-context.cpp#L483) reads stdin when no prompt; line506 exits on EOF. An empty-prompt CLI under current DEVNULL stdin is not a demonstrated persistent tokenizer service. A supplied prompt would initiate generation, violating tokenizer-only separation.
- [server.cpp:178](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/server.cpp#L178) registers native `/completion`; line200 registers `/tokenize`.
- [server-context.cpp:6379](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/server-context.cpp#L6379): tokenizer defaults add_special=false,parse_special=true; with_pieces=false returns an integer `tokens` array. The adapter explicitly sets add_special=true and parse_special=true to match plain-string native completion input at [line5356](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/server-context.cpp#L5356). [server-common.cpp:1105](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/server-common.cpp#L1105) passes those flags to tokenize_mixed. No chat-template or byte/4 estimate is substituted.
- [server-task.cpp:332](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/server-task.cpp#L332) native final JSON includes stop=true,tokens_predicted,tokens_evaluated,truncated,stop_type,stopping_word. [line1051](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/server-task.cpp#L1051) partials carry stop=false, text and cumulative counts. [server-context.cpp:2416](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/server-context.cpp#L2416) clears final content/tokens in streaming mode; lines2429–2437 bind counts to n_gen and task token count.
- [server-context.cpp:4886](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/server-context.cpp#L4886) increments generated count after sampling. [line2198](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/server-context.cpp#L2198) handles length limits; line2254 maps EOG to EOS stop. Thus generated counts need not equal text chunks; terminal EOS may add no visible text. [server-task.cpp:243](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/server-task.cpp#L243) serializes eos/word/limit/none distinctly.
- [server-common.cpp:1758](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/server-common.cpp#L1758) formats LF-only `data: JSON\n\n`. [server-context.cpp:5508](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/server-context.cpp#L5508) ends native streams without OpenAI `[DONE]`; line5540 emits comment pings. The adapter requires native terminal JSON plus a clean body EOF, not `[DONE]` or a partial HTTP response.
- [server-schema.cpp:46](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/server-schema.cpp#L46): n_predict0 still evaluates the prompt into cache; it is not tokenizer-only. Line80 permits final response_fields projection; line270 accepts json_schema. [server-common.cpp:145](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/server-common.cpp#L145) prompt_n is processed tokens,cache_n cached tokens; neither alone replaces total tokens_evaluated.
- [include/llama.h:1266](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/include/llama.h#L1266): C API llama_tokenize returns actual count or negative required capacity/INT32_MIN overflow. This is a possible reuse route, not evidence that the staged export/model ABI has been verified. C++ `llama_server(common_params&,...)` is not a stable ctypes C interface.

## Alternatives and selection

| Approach | Build3 reuse | Remaining barrier / decision |
|---|---|---|
| Existing CLI embedded server plus isolated native HTTP client | Preferred protocol candidate; no upstream recompilation inherently needed | Random-port discovery/ownership, lifetime without unintended generation, separate client process, exact client/stdlib loader files, listener/syscall/FD setup and effective thread/PID usage need review. All are proposals only |
| Direct existing libllama C ABI in a contained child | Potential no-listener/no-rebuild tokenizer route | Actual staged library/export inventory, pinned structure layouts, safe model/vocab lifecycle, grammar/sampling/counter/stop binding and child loader profile unverified. No ctypes model load performed |
| Assume llama-server/tokenizer executable or use chat UI/stdout counts | Not defensible | Those executables are not established in the stage; UI/rates/chunks lack complete native accounting. Not implemented |
| Recompile a dedicated helper/server | Would add a build | Not authorized or presently justified; fallback only after a specific feasibility finding and separate approval |

Selected implementation: native HTTP body protocol validation, decoupled from transport. Actual native route remains unselected/HOLD until passive inventory and a precise reuse proposal resolve the barriers. No hidden generic executor, listener or dependency was added. A future HTTP transport must qualify the exact augmented namespace, exclude external interfaces/routes/credentials, bind the listener to the owned process/loopback only, reject redirects/proxies/foreign endpoints, bound HTTP framing/header/body parsing and include diagnostics within the existing8KiB capture ceiling. Current040 namespace proof does not cover these new behaviors. Likewise a direct ABI route needs its own file-only child qualification. Neither may load the model in the supervisor process.

## Implemented parser and admission behavior

The fixed prompt contains no market data or tools and asks only `{"status":"RESEARCH_ONLY","authority":"NONE"}`. The schema is reused unchanged from040; this transport milestone does not replace analyst-v1 or modify S1/S2/S3/reversal calculations. Both tokenizer and completion requests use the exact same plain string and special-token flags. First-response uses n_predict64,cache_prompt=false,stop=[],temperature0 and explicit schema/final field projection.

Bounds: a shared8192-byte phase budget counts parser input and supplied diagnostics, at most4096 bytes per SSE event,130 events, bounded JSON depth/nodes,30s monotonic deadline and checked context callback. LF-only pinned frames, arbitrary byte segmentation and UTF-8 splits are handled; CRLF/multiline/id/foreign profiles refuse. Duplicate/malformed/nonfinite JSON, missing or contradictory counts, regressing/replayed partials, foreign slot/index, counts above64, context overflow, non-EOS/word/limit stops, truncation, unexpected fields, missing terminal, incomplete EOF, duplicate terminal/trailing bytes and invalid compact output all fail closed. Rejection poisons the decoder. Strict rejection may yield HOLD on unexpected legitimate upstream behavior; it does not fabricate PASS.

Returned counters are explicitly unverified source reports. Synthetic IDs/counts never become Qwen measurements or an inference receipt. No counts are inferred from chunk number, text bytes or speed. Schema-valid output alone is not numerical correctness, useful reasoning or trading readiness.

The fresh adapter contract binds the complete unchanged040 parent-plan hash, model/artifacts/loader mounts, new code hashes, boot, exact per-phase request bodies and inherited limits. Both native argv values are null. A read-only admission-context check reuses040.revalidate, health and same-binding namespace/smoke receipt checks; it always returns model-phase HOLD. It never extends600s qualification,120s approvals/other phase receipts,1800s plan or15s heartbeat TTL.

The in-memory OfflineSession is an explicitly synthetic state-machine harness, not a native authorization ledger: separate request/scope/phase/expiry-bound approvals, one attempt per phase, tokenizer-before-response, unchanged120s intermediate-receipt policy, context/STOP/boot/binding drift checks, bounded phase time and strict synthetic exit/reap/cgroup cleanup evidence. Failure cannot publish a result and consumes an admitted attempt. Its approvals are not accepted by040. A real future approval must independently bind both040 parent and041 contract, exact admitted command/protocol, current host/observer/boot, phase-specific qualification and measured cleanup/resources. None exists in this delivery.

All child limits remain in the inherited040 implementation: wall30s,CPU20s,memory3GiB,swap0,PIDs8,one CPU,nice10,context2048,output64,batch64,combined output8KiB and availableRAM>=4GiB. The offline parser does not establish native CPU/memory/thread behavior or namespace isolation. No cap, mount, process, syscall or default admission was relaxed.

## Test and demonstration evidence

```sh
python -B -m unittest discover -s tests -p test_native_adapter_041.py -v
# 53 PASS,0.800s
python -B -m unittest discover -s tests -v
# Python3.12.14:988 PASS,21.872s
/usr/bin/python3 -B -m unittest discover -s tests -v
# Python3.13.5:988 PASS,19.729s
node tests/test_paper_029.cjs
# 26 PASS
node tests/test_restore_030.cjs
# 14 PASS
node tests/test_market_031.cjs
# 8 controlled groups PASS
python -B -m research.native_adapter_041 demo
# OFFLINE_SYNTHETIC_PROTOCOL_PASS; reported fixture counts3/3; native_execution_count0
```

Python3.13 retains ten inherited SQLite ResourceWarnings, unsuppressed. Tests exercise every split boundary and byte-wise streaming, strict accounting/framing/refusals, cap64 EOS versus limit, shared output cap, timeout, phase separation, forged/expired/replayed synthetic approvals, stale context/boot/STOP, incomplete stream and cleanup failures. The existing full040 regressions cover unchanged resource/integrity/reap safeguards. Demo tests forbid sockets, subprocess launch and CDLL loading. No native model/loopback test occurred; no actual native result is claimed.

## Minimal owner-local read-only commands after review

In the new reviewed checkout, verify the exact reported PR head, run only the focused suite and synthetic demo. No repeat of935/988 desktop tests or rebuild is requested:

```sh
git rev-parse HEAD
/usr/bin/python3 -B -m unittest discover -s tests -p test_native_adapter_041.py -v
/usr/bin/python3 -B -m research.native_adapter_041 demo
/usr/bin/python3 -B -m research.native_adapter_041 inventory \
  --build-job /home/tazmanked/boss-runtime-037/attempt-038-build3 \
  --model /home/tazmanked/boss-models-039/qwen2.5-1.5b-instruct-q4_k_m.gguf
```

Inventory is read-only and hashes the existing private model; keep detailed paths/hashes private and return only the file/SONAME/NEEDED summary or exact refusal. It neither starts supervision nor authorizes a native call. Do not repair/reinstall/change permissions in response to a refusal. Termination of the old temporary supervision remains an owner observation to confirm separately; no old approval/scope should be resumed.

Optional fresh admission **design only**, no files written and no apply/execute option:

```sh
/usr/bin/python3 -B -m research.native_adapter_041 proposal \
  --build-job /home/tazmanked/boss-runtime-037/attempt-038-build3 \
  --model /home/tazmanked/boss-models-039/qwen2.5-1.5b-instruct-q4_k_m.gguf \
  --job /home/tazmanked/boss-runtime-041-attempt1 \
  --host-directory /home/tazmanked/boss-host-041-attempt1 \
  --review-ref OWNER_CODEX_041_REVIEW
```

The proposal reuses040 dry-run preparation and the previously accepted local-build/publisher-reference policy. It does not create/reuse a live session or approve native model phases. Future transport activation would need a new reviewed immutable scope, fresh same-bound supervision/qualification, separate one-shot tokenizer-only approval and subsequent distinct first-response approval. Do not use n_predict0 as tokenizer-only or pass a prompt to keep the CLI alive. No native smoke/tokenizer/inference commands are authorized or supplied here.

## Remaining blockers and smallest decision

1. Collect the exact passive staged file/dependency inventory; dynamic exports and ABI remain unverified. Source build targets do not fill this gap.
2. Choose one bounded Build3 reuse route after that inventory: isolated CLI lifetime/client/listener design, or exact C ABI contained child. Approve only the specifically required process/mount/FD/listener/syscall changes for offline implementation and qualification; no generic relaxation or new build presumed.
3. Native endpoint ownership, real HTTP framing, no-external-network proof, current host/observer/boot, child resource behavior, cold-load30s/20s/3GiB/PIDs8 feasibility and actual64-token completion remain unmeasured. Existing startup success does not establish them. Physical hardware uncertainty persists.
4. Actual native tokenization and first response each need separate owner approval after review. All synthetic receipts are ineligible. Numerical and AI-quality validation are later milestones; trading authority remains NONE.

Recommendation: review the working offline adapter and request the passive inventory first. Retain native HOLD rather than rebuild or guess a binary/ABI. No actual smoke, tokenizer/inference/model load, native instruction probe, new listener/client, package/model download/install, upstream build, owner target execution, live market request, original artifact/model/source/recorder/AEP/strategy/ZUMERAVO change, workflow dispatch, deployment or merge occurred. STOP FOR OWNER AND BOSS AI REVIEW.
