# CODEX 038 Hotfix 2 — pinned CMake compatibility

2026-11-29 Asia/Taipei. Existing Issue #71 / Draft PR #72.
Parent: `ac15f949996e137fe60b241269e819afc16ee71a`.
PR #70 stays unchanged at `4f5cbd8dbeceee05017126b1f11071ee6d06e7d6`.
[Exact owner authorization and target evidence](https://github.com/tazmanked-bot/boss-trader-lab/issues/71#issuecomment-7248014656).

## Result and precise change

Remove only `FETCHCONTENT_FULLY_DISCONNECTED=ON` and
`FETCHCONTENT_UPDATES_DISCONNECTED=ON` from the pinned CODEX036/037 recipe.
Every other flag/value is unchanged. Both recipe generation and required-cache
validation use the same revised FLAGS. Cache validation additionally refuses either
obsolete FetchContent entry, including ON, so a stale cache cannot masquerade as a
fresh profile. Unused-variable/download/update/fallback refusals are **unchanged**:
no warning allowlist, output filtering, ignored warning block or fallback was added.
The old configure log must still fail validation. Future configure must actually
stop emitting the unused-variable warning; synthetic success does not establish it.

The source remains pinned to llama.cpp commit
`0978a6e9022fb9bd6874b86154ee304e81929b9f`, tree
`5e472b707005dec79feedd0942c3814fb88b9a6d`. No upstream file or original local source
was modified, and no .git was restored into the export. Network isolation remains
independent of these CMake flags: bubblewrap `--unshare-all`, cleared environment,
read-only exported source/toolchain, fixed commands and qualification remain intact.
All ELF/hash/library/artifact checks, one-shot consumption, observer/session gates,
4 GiB headroom, 3 GiB child RAM, zero swap, 64 PIDs, one CPU/job, nice10,
7200s wall and 5400s CPU limits are unchanged. Genuine inference/AEP Gate B HOLD;
BUY AUTHORIZATION NONE; physical hardware uncertainty unresolved.

## Verified source evidence

The GitHub connector could read the exact pinned commit and its tree. All 108
CMakeLists.txt / .cmake files were inspected for includes, subdirectories,
FetchContent/ExternalProject, downloads and custom commands. Their raw bytes were
independently checked against their tree Git blob IDs. The manifest records SHA-256,
Git blob ID, size and dependency/custom-command locations:
[immutable-source evidence](evidence/cmake-profile-hotfix-038.json).
This is static source review, not an executed CMake trace. Package/model archives
were not downloaded and no upstream executable/configure/build was run.

All llama.cpp links below use that exact commit:

| Path / lines | Relevant path and fixed profile |
| --- | --- |
| [Root CMakeLists.txt:219–270](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/CMakeLists.txt#L219) | Local ggml, src, vendor, common and tools. Tests/examples/app OFF. Server ON is necessary for this revision's CLI dependency chain, not authority to run a server. |
| [ggml/src:428](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/src/CMakeLists.txt#L428) | Backend subdirectories are conditional on their backend options. Reviewed CPU profile keeps accelerator/download-capable backends disabled. |
| [CPU:630–692](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/src/ggml-cpu/CMakeLists.txt#L630) | KleidiAI includes FetchContent only inside GGML_CPU_KLEIDIAI, fixed OFF. AVX/AVX2/FMA CPU remains selected; native dispatch and all-variant builds remain OFF. |
| [cpp-httplib:42–128](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/vendor/cpp-httplib/CMakeLists.txt#L42) | BoringSSL / LibreSSL FetchContent branches OFF; OpenSSL OFF. Local bundled httplib still compiles. |
| [common:156–186](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/common/CMakeLists.txt#L156) | LLGuidance ExternalProject/cargo path OFF. FetchContent flags would not generally secure ExternalProject anyway. |
| [ggml/src:227–338](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/src/CMakeLists.txt#L227) | OpenMP installer/license downloads and copy target behind GGML_OPENMP_FETCH, OFF; OpenMP OFF. |
| [CUDA:75](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/src/ggml-cuda/CMakeLists.txt#L75) | CCCL FetchContent unreachable with GGML_CUDA OFF. Other ExternalProject/custom-generator paths in Vulkan, Hexagon, virtgpu and ZenDNN are outside the disabled backend gates. Their locations are recorded in the manifest. |
| [tools:24–36](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/CMakeLists.txt#L24) | Server-gated UI/CLI/server paths are included. Connect binary download/custom target is excluded by LLAMA_CONNECT OFF; RPC and Metal tuning are OFF. |
| [CLI:11–22](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/cli/CMakeLists.txt#L11) / [server:37–61](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/server/CMakeLists.txt#L37) | llama-cli → llama-cli-impl → llama-server-impl → llama-ui + server-context/mtmd/common. UI assets custom target is reachable at BUILD time, not just configure. No server is launched by building this target. |
| [UI:44–65](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/ui/CMakeLists.txt#L44) / [script:523–590](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/scripts/ui-assets.cmake#L523) | Build-time native CMake generation remains reachable. BUILD_UI and HF_ENABLED are passed the fixed LLAMA_BUILD_UI OFF / LLAMA_USE_PREBUILT_UI OFF, excluding npm and HF downloads. A bundled dist could be embedded; absent assets produce an explicit no-assets warning. Existing stale-provisioning/download refusal remains. No asset download is proposed. |
| [mtmd:8–10](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tools/mtmd/CMakeLists.txt#L8) | LLAMA_SUBPROCESS OFF forcibly disables MTMD_VIDEO, consistent with owner evidence. No ffmpeg invocation added. |
| [tests:330](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/tests/CMakeLists.txt#L330) / [example:21](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/examples/eval-callback/CMakeLists.txt#L21) | Model-download helper excluded by LLAMA_BUILD_TESTS OFF / LLAMA_BUILD_EXAMPLES OFF. No upstream test/model target is invoked. |

None of the active paths includes FetchContent or reads these two option names.
[CMake 3.31.6 FetchContent.cmake:1924–1925](https://github.com/Kitware/CMake/blob/v3.31.6/Modules/FetchContent.cmake#L1924)
defines them only when that module is included. They are not global network policy,
and UPDATES_DISCONNECTED does not prohibit initial downloads. Removing those unused
CLI variables is therefore justified **only for this immutable profile**. Any source,
command or dependency-profile change requires review; existing PLAN_SCOPE and
cache feature checks refuse deviations. A future dependency cannot inherit this
review merely because a disconnected flag is present.

Root/common/ggml local compiler/feature probes and local Git build-info queries
were reviewed as local configure operations, not dependency downloads. The export
intentionally excludes .git. [common:11–33](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/common/CMakeLists.txt#L11),
[build-info:19–38](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/cmake/build-info.cmake#L19)
and ggml's local Git queries explain the missing-repository / unknown-commit
messages. They do not invalidate the independently pinned source inventory. Logs
remain preserved; no Git metadata is copied back and no generic warnings are hidden.
Standard installed CMake/compiler modules remain subject to the existing reviewed
local toolchain trust boundary; this source review is not a reproducible toolchain
or a claim about a build that has not executed.

## Evidence provenance and tests

Owner-reported actual results at the parent head: Debian 13; CMake 3.31.6; GCC
14.2.0; bubblewrap 0.12.0; systemd user scope resolved EACCES without sudo; independent
transient observer restored continuity (original early-stop cause unknown);
16/16 qualification checks true; library resolution PASS; detached timeout/reap
and empty cgroup PASS; authenticated host proof 4 unique heartbeats /16 seconds;
matching session approval. Configure exited 0 with 1724 bytes and reaped/empty
containment, but the supervisor correctly refused unused variables after 1.3886s.
No llama-cli target or artifact/inference followed. These are Issue #71 owner
statements, not fresh independent measurements here. The full private 1724-byte
log is not available to Codex; the test fixture reconstructs the quoted warning
and surrounding reported messages and is not a byte-for-byte target transcript.

Consumed plan, preserved without edits:
`f92f2cf5ef1f706f6dee563855d117f8dfdb87f013477e7eaf016d6b1704d90a`.
That attempt/approval is spent and cannot be resumed or reused.

| Command | Actual Codex offline result |
| --- | --- |
| `python -B -m unittest discover -s tests -p test_cmake_profile_038.py -v` | 15 PASS, 0.100s |
| `python -B -m unittest discover -s tests -p 'test_*038.py' -v` | 65 PASS, 1.779s |
| `python -B -m unittest discover -s tests -p test_controlled_build_037.py -q` | 39 PASS, 2.928s |
| `python -B -m unittest discover -s tests -v` | Python 3.12.14: 800 PASS, 14.477s; no skips |
| `/usr/bin/python3 -B -m unittest discover -s tests -v` | Python 3.13.5: 800 PASS, 14.650s; no skips |
| `node tests/test_paper_029.cjs` / `test_restore_030.cjs` / `test_market_031.cjs` | 26 /14 /8 groups PASS |

Ten inherited SQLite unclosed-database ResourceWarnings on Python 3.13 remain
unsuppressed. New cases cover exact quoted owner warning, unknown/mixed/separate
unused blocks, downloads/update/fallback, required/obsolete cache entries, changed
dependency options, exact two-flag scope, source/recipe changes, limits and gates.
Harmless Python subprocess substitutes demonstrate both configure-refusal before
step two with immutable consumed evidence, and corrected synthetic continuation
with one-shot refusal. Their source/qualification/cgroup dependencies are injected:
they do not prove real namespaces, CMake consumption, ELF artifacts or compilation.
No CMake configure/build, model, inference, exchange/time request, installation,
systemd unit action or owner-machine execution was performed by Codex.

## Consolidated owner validation and lifecycle

### Next safe action: source review and offline regression only

Review this draft and exact new head from the delivery report. Use a separate review
checkout/worktree, leaving recorder, operational checkout and failed job untouched.
Do not overwrite existing local changes. Fetch source through the existing approved
repository route, then verify `git rev-parse HEAD` against that exact reviewed hash.
Run from the new reviewed checkout:

```sh
git rev-parse HEAD
/usr/bin/python3 -B -m unittest discover -s tests -p 'test_*038.py' -v &&
/usr/bin/python3 -B -m unittest discover -s tests -v
```

The remaining sequence documents the owner's verified launch form for a **future
separately authorized attempt**. It is not current approval to prepare/run an actual
configure/build. Do not run approve/build merely because commands are documented.

### Fresh job and unchanged compatible inputs, after owner review

Use actual existing absolute paths; do not invent a cgroup/delegation or change its
permissions. Keep existing source, cgroup_parent, protected roots, recorder identity,
health file, host policy/directory, system-library and toolchain-review inventory.
Reuse inventories only if their genuine bytes/hashes are unchanged. Portable-runtime
manifests claiming old build_flags are historical evidence; do not edit them to
appear compatible. Configuration schema is unchanged; only a new job path is needed.
Create a separate private config, never overwrite the consumed job/config/evidence:

```sh
# Fill these actual reviewed paths in your existing login/user-systemd session.
export BT_REPO=/home/tazmanked/boss-trader-038-hotfix2-review
export BT_OLD_CONFIG=/absolute/existing/private/config-038.json
export BT_CONFIG=/absolute/existing/private/config-038-hotfix2.json
export BT_JOB=/absolute/existing/private/attempt-038-hotfix2
cd "$BT_REPO" || exit 1
/usr/bin/python3 -B - <<'PY'
import json, os
from pathlib import Path
from research.controlled_build_037 import read_json, new_json
from research.qualification_035 import provision as p
old=Path(os.environ['BT_OLD_CONFIG']);new=Path(os.environ['BT_CONFIG']);job=Path(os.environ['BT_JOB'])
p.secure(old);p.secure(new.parent);p.secure(job.parent)
p.need(new.is_absolute() and job.is_absolute() and new != old, 'NEW_CONFIG_REQUIRED')
p.need(not job.exists() and not job.is_symlink(), 'NEW_PRIVATE_JOB_REQUIRED')
config=read_json(old);config['job']=str(job)
new_json(new,config)  # exclusive 0600 creation; all other values retained
PY
# Verified owner launch form: not sudo, chmod, controller relaxation or PID migration hacks.
bt038() { systemd-run --user --scope --quiet /usr/bin/python3 -B -m research.controlled_build_037 "$@"; }
bt038 preflight --config "$BT_CONFIG"
bt038 prepare --config "$BT_CONFIG"
# Only after the dry-run/source/plan scope has been reviewed:
bt038 prepare --config "$BT_CONFIG" --apply
export BT_PLAN="$BT_JOB/plan.json"
bt038 status --plan "$BT_PLAN"
```

Inspect every result; stop on refusal. `--scope` changes only the launch context
using the existing user manager; it does not itself prove permissions or containment.
It resolved migration EACCES on the owner's earlier target, not every possible
hierarchy. No sudo, controller reconfiguration or weakened attachment is proposed.
The original reviewed cgroup/namespace checks must still pass on this new plan.
Source export preparation does not run configure, but creates a new immutable plan.
Old prepare/qualification/approval records cannot migrate into this job.

### Independent observer continuity

Inspect the current owner-created transient observer before changing anything:

```sh
systemctl --user --no-pager show boss-build-observer-038.service \
  --property=ActiveState,SubState,MainPID,Result,ExecMainStatus
```

If it is still healthy, retain it and its genuine five-second evidence; the new
plan and host session must bind that exact observer. Do not restart it mid-session.
If it ended, first stop/revoke any old host session and verify no build/qualification
is active. Only following review, start one bounded replacement transient service
from the reviewed checkout (not the recorder service/timer). Existing private health
output can be replaced only through `--replace-stale`'s identity/dead-producer checks:

```sh
systemd-run --user --unit=boss-build-observer-038-hotfix2 --collect \
  --property=WorkingDirectory="$BT_REPO" --property=UMask=0077 \
  --property=Restart=no --property=RuntimeMaxSec=7500 --property=TimeoutStopSec=10 \
  /usr/bin/python3 -B -m research.recorder_health_037 \
  --config "$BT_CONFIG" --seconds 7500 --replace-stale
systemctl --user --no-pager show boss-build-observer-038-hotfix2.service \
  --property=ActiveState,SubState,MainPID,Result,ExecMainStatus
```

No enable, installation, timer or persistent unit file is involved. This bounded
replacement publishes only its private health evidence and reads the existing
status.json plus fixed recorder timer/service properties. Never touch the operational
recorder units or synthesize healthy timestamps. `systemctl active` alone is not
proof: existing validation checks actual collection age/cadence, observer PID/start/
boot/code/session and receipt freshness. The unknown early-stop root cause remains
unresolved; retain private unit result/timing evidence if it repeats, without raw
private journal publication. Runtime expiry or loss must revoke readiness.

### New host session, harmless qualification, then a separate decision

Windows scripts did not change in Hotfix 2. Keep the exact verified Hotfix 1 copies
and existing known_hosts/encrypted key/agent. Do not bypass policy or re-create keys.
Use the new checkout/plan/SHA printed by the new preparation; do not reuse the
consumed plan's SHA. In the existing approved PowerShell session, using the previously
verified variables `$Task`, `$VBox`, `$KnownHosts` and `$VmUuid`:

```powershell
$GuestRepo='/home/tazmanked/boss-trader-038-hotfix2-review'
$GuestPlan='ACTUAL_NEW_ABSOLUTE_JOB_PATH/plan.json'
$PlanSha='ACTUAL_NEW_REVIEWED_64_HEX_PLAN_SHA'
& "$Task\HostSupervisor038.ps1" -GuestRepo $GuestRepo -GuestPlan $GuestPlan `
  -PlanSha256 $PlanSha -VmUuid $VmUuid -KnownHosts $KnownHosts `
  -VBoxManagePath $VBox -Seconds 7500 -NewSession
```

`-NewSession` refuses a live receiver; it is not an override. No old STOP/attempt
marker is deleted. Maintain this session and the exact observer while running the
separately reviewed harmless qualification, from the Debian terminal defined above:

```sh
/usr/bin/python3 -B -m research.host_supervision_038 check --plan "$BT_PLAN"
/usr/bin/python3 -B -m research.host_supervision_038 prove --plan "$BT_PLAN"
bt038 qualify --plan "$BT_PLAN"
```

Review new plan digest, exact source/commands/flags/tool hashes, all qualification
proofs and current same-session heartbeat. A changed/restarted observer or host
session invalidates that binding. Qualification remains fresh only within the
existing same-boot 1800-second checks; approvals are written with 900-second expiry.
Host evidence expires after 15s; a five-second periodic publisher cannot turn an old
900-second collection into a new one. Preserve actual cadence/freshness validation.

**STOP HERE for new explicit owner/BOSS AI authorization before any actual build.**
The following exact command form is provided only for that later decision, after a
new reviewed approval reference is supplied. It is not to be executed in this task:

```sh
# FUTURE SEPARATELY AUTHORIZED ONE-SHOT ATTEMPT ONLY; no current authorization.
bt038 approve --plan "$BT_PLAN" --review-ref 'NEW_EXACT_OWNER_AUTHORIZATION_REF' \
  --output "$BT_JOB/owner-approval.json" --accept-operational-host-policy
bt038 build --plan "$BT_PLAN" --approval "$BT_JOB/owner-approval.json"
```

Keep the same healthy observer/host session for both. Failure consumes the attempt;
never edit/reuse its approval, cache, result, STOP, logs or attempt marker. No retry
is authorized. A successful configure still requires cache validation, bounded
compilation, artifact ELF/hash/library/RUNPATH verification and owner review; it
cannot authorize inference or a server/market/trading operation.

### STOP and cleanup

From Debian, with the reviewed new plan, owner STOP remains:

```sh
bt038 stop --plan "$BT_PLAN"
/usr/bin/python3 -B -m research.host_supervision_038 stop --plan "$BT_PLAN"
/usr/bin/python3 -B -m research.host_supervision_038 check --plan "$BT_PLAN"  # must refuse
```

Ctrl+C/EOF/disconnect/expiry at Windows also revokes. During any future attempt,
wait for the existing supervisor's cgroup-kill/empty and direct-child-reap receipt;
do not equate a closed terminal with cleanup success. If cleanup is unverified,
retain HOLD and evidence. Once no attempt is active and host admission is revoked,
stop only a replacement observer service that you started for this attempt:

```sh
systemctl --user stop boss-build-observer-038-hotfix2.service
```

Do not stop an unrelated/original observer or the recorder, delete evidence, remove
STOP markers, reset failed builds or modify cgroup/SSH/VM settings. Stopped observers
publish invalid evidence; stopping the observer is not an admission workaround.

## Remaining limitations and owner decision

The compatibility correction is supported by pinned static source and deterministic
regressions; actual revised target configure/cache/build remains UNVERIFIED and was
not attempted. Owner evidence proves the prior measurement/session at its time,
not current desktop stability or future compilation safety. No authentic artifact,
new qualification or new authorization exists for this revision yet. Physical host
freeze cause, earlier observer interruption and post-configure resource/loader
behavior remain unresolved; trusted UTC is not established by host heartbeat.

Smallest safe owner action: review the two-flag/cache change and immutable-source
matrix, then run the offline tests above. Decide separately whether to authorize
fresh preparation/qualification and, after reviewing that evidence, one new controlled
attempt. No package/model downloads, installations, system setting changes, real
configure/build/inference, recorder/AEP/model/original runtime edits, workflow dispatch,
merge/deploy, orders or paid services occurred. NT$0.

STOP FOR OWNER AND BOSS AI REVIEW.
