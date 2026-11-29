# CODEX 038 Hotfix 3B — F16C profile with current guest validation

2026-11-29 Asia/Taipei. Issue #71, existing Draft PR #72.
Starting head: `df6ca79d21d395f54f256df1b29c0c1937db9b27`.
PR #70 unchanged: `4f5cbd8dbeceee05017126b1f11071ee6d06e7d6`.
[Owner authorization and historical register evidence](https://github.com/tazmanked-bot/boss-trader-lab/issues/71#issuecomment-7249077679).

## Implemented result and remaining HOLD

The sole fixed recipe flag change is **GGML_F16C OFF → ON**. Pinned upstream commit
`0978a6e9022fb9bd6874b86154ee304e81929b9f` /tree
`5e472b707005dec79feedd0942c3814fb88b9a6d` and pristine Git/export verification
are unchanged. No const patch, repin, native autodetection, AVX512 or other ISA flag
change, -fpermissive, warning suppression or toolchain change was made.

Current Linux guest validation now requires avx, avx2, fma, f16c and xsave on **every
online CPU**, a conservative superset of the supervisor's eligible affinity set.
Incomplete first-vCPU evidence is insufficient. Online/affinity sets are checked
again after reading cpuinfo; duplicates, missing/malformed records, unreadable
interfaces, heterogeneous required features or contradictory topology refuse.
There is no fallback to historical JSON, a CPU model name or manual capability flag.

This implementation is ready for owner review and the new read-only CPU check.
**Target admission, revised configure/build and numerical/native execution remain
UNVERIFIED; Build3 remains HOLD pending fresh evidence and separate explicit owner
approval.** No actual upstream configure/build/inference was run here.

## Why direct Windows XCR0 is not a prerequisite for this guest-only workload

The latest authorization asks for a proportionate execution-state evidence policy.
The accepted policy uses fresh Linux kernel-enabled guest features as an OS-mediated
usability check; it does not pretend to read XCR0 or execute F16C. It is deliberately
limited to Linux x86_64 guests and positively requires the complete feature set.

Primary sources reviewed:

- [Linux v6.12 cpuinfo documentation](https://github.com/torvalds/linux/blob/v6.12/Documentation/arch/x86/cpuinfo.rst#L30)
  explains that present flags indicate kernel-enabled/supported capabilities. It also
  cautions that absent flags are ambiguous and recommends libc facilities for general
  application feature discovery. Our gate is a conservative positive requirement,
  not a universal detector: absence means HOLD, not proof that hardware lacks support.
- [Linux per-CPU xstate initialization](https://github.com/torvalds/linux/blob/v6.12/arch/x86/kernel/fpu/xstate.c#L169)
  configures OSXSAVE and writes the user xstate mask when a CPU is onlined. Its
  [failure path](https://github.com/torvalds/linux/blob/v6.12/arch/x86/kernel/fpu/xstate.c#L718)
  clears XSAVE when initialization cannot be used.
- [Linux feature dependencies](https://github.com/torvalds/linux/blob/v6.12/arch/x86/kernel/cpu/cpuid-deps.c#L24)
  link AVX to XSAVE and FMA/AVX2 to AVX. F16C is separately required; AVX2/FMA alone
  is not substituted for F16C. Requiring all five avoids treating a lone F16C flag
  as complete AVX execution-state evidence.
- [Microsoft's official CPUID reference](https://learn.microsoft.com/en-us/cpp/intrinsics/cpuid-cpuidex?view=msvc-170)
  documents feature reporting and example leaf1 ECX FMA/XSAVE/OSXSAVE/AVX/F16C bits
  12/26/27/28/29 and leaf7 EBX AVX2 bit5. Those are feature reports, not XCR0 values.

This is an explicit policy judgment based on these OS/CPU interfaces. The Linux
v6.12 sources explain the policy; they are not a claim that the owner's exact kernel
image was independently verified. The current boot ID and kernel release are recorded
and bound when the owner runs the new checks. Contradictory newly supplied host/guest feature evidence must retain HOLD and be
reviewed, not silently reconciled through a model-name assumption. The existing
trust in the guest kernel,
hypervisor and host remains; this does not protect against a malicious/defective
kernel or falsely emulated CPU. No new native probe is necessary for this conservative
OS-reported policy. A future direct instruction probe would require separate explicit
owner authorization and must not be silently substituted now.

A Windows-user XCR0 reading is neither a guest XCR0 reading nor a necessary measurement
of the architectural context in which this Linux-only artifact would run. No Windows
native artifact/inference is being admitted. Therefore direct **host** XCR0 is not a
required gate for this scope. Guest Linux enabled-feature validation is used instead
of requiring a new native XGETBV probe. The output explicitly says direct XCR0 was
NOT_PERFORMED and real instruction execution NOT_TESTED. This is not physical-host
stability evidence, authenticated UTC, numerical verification or inference authority.

Hotfix3's host-XCR0 gap remains an unmeasured register, not a secretly cleared PASS.
It was a research assessment, not an implemented host-XCR0 security control. Existing
Windows heartbeat, observer, namespace, owner/session, source/ELF and one-shot controls
are unchanged; new per-CPU and scope checks strengthen the old AVX2/FMA-only guard.

## Owner evidence: what it establishes

The latest owner comment reports a successful existing bounded VBoxManage host query:

| Owner-reported field | Interpretation |
| --- | --- |
| Leaf1 ECX `7ed8320b` | FMA, XSAVE, OSXSAVE, AVX and F16C bits present. |
| Leaf7 EBX `209c01a9` | AVX2 bit5 present. |
| Leaf D.0 EAX `00000007` | Supported state-component mask, **not a direct XCR0 measurement**. |
| Leaf D EBX/ECX `00000340` | Reported save-area sizes; not XCR0 values or proof of guest state. |
| Guest Debian x86_64, two online CPUs 0/1, flags sampled twice on first vCPU | Supports plausibility for one vCPU only; not coverage of CPU1, current affinity or a fresh whole-guest check. |

These are historical owner-supplied observations, not Codex measurements. They do
not become a stored admission token. Direct XCR0 remains unmeasured on both OSes.
Current CPU1/all-online exposure is **UNVERIFIED** until the owner runs cpu-check.
The previous Build2 plan/attempt/approval stays consumed and stopped; nothing in this
change resumes it or restarts the stopped host channel/observer.

## Upstream intrinsic branch and interactions

[CPU CMake:343–370](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/src/ggml-cpu/CMakeLists.txt#L343)
adds `-mf16c` and the GGML_F16C definition when ON in the existing non-native GCC
profile. That emission is source-reviewed and **expected**, not measured from a new
configure. Cache validation requires GGML_F16C=ON; recipe equality, exact source pin
and tool hashes bind the selected path. A later authorized build must retain its
actual compile_commands/build evidence showing the expected flag and artifact checks.
No new unreviewed CMAKE_CXX_FLAGS override or global -mf16c workaround was added.

[repack.cpp:27–105](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/src/ggml-cpu/arch/x86/repack.cpp#L27)
selects F16C intrinsic macros instead of the mutable-pointer helper definitions that
caused Build2's errors. The normal/repeat/rearranged macros use const pointer loads,
mask/shuffle and `_mm256_cvtph_ps`. All relevant sites catalogued in Hotfix3 remain
covered: 12 normal, 2 repeat and 3 rearranged active AVX macro uses. AVX512 paired/
repeat branches remain disabled. AVX/AVX2/FMA stay ON; native autodetection, SSE42,
BMI2, AVX512 and all-variant selection remain unchanged. The same GCC14 toolchain is
retained, not replaced. Source inspection supports avoidance of this particular
const-helper error; it does not certify that the whole target builds successfully.

[simd-mappings.h:149–174](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/src/ggml-cpu/simd-mappings.h#L149)
also changes F16C-selected conversion paths: the pinned source deliberately retains
a lookup table for scalar FP16→FP32 while selecting native FP32→FP16. Its
[AVX vector conversion branch](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/src/ggml-cpu/simd-mappings.h#L663)
uses native half load/store conversions. Related vec.h and x86/quants.c uses were
reviewed. This affects native conversion selection beyond a single helper; it does
not change model files, high-level formulas or quantization format. Rounding/edge
case/numerical equivalence and real-model behavior are **not verified** by synthetic
CPU flags or static review, and genuine inference stays HOLD.

## Implementation, binding and bounded failure behavior

- `portable_runtime_036.compatibility()` directly reads current procfs/sysfs plus
  scheduler affinity. No external process, CPUID/XGETBV stub, owner JSON or network
  request is used. cpuinfo is capped at 1MiB; CPU-list input at 64KiB, 4096 CPUs and
  ID65535. These are new parsing caps, not enlarged compilation resource limits.
- The result records policy, architecture, boot ID, kernel release, online and
  eligible CPU IDs and per-CPU required features. It contains no claimed register
  value, native test PASS or generic health/admission override.
- A new plan stores that CPU scope. Fresh preparation/budget checks and revalidation
  compare fresh readings; old/missing/foreign/changed scope refuses. No timestamped
  JSON import can skip current measurement. Stable required-feature scope is bound,
  rather than volatile CPU MHz/full cpuinfo bytes. Unchanged scope can be freshly
  verified repeatedly; old snapshots cannot stand in for current reads.
- The profile/compatibility module's hash is now also inventoried in the plan. The
  existing exact commands, tool hashes, plan digest, qualification digest and owner
  approval bind code/recipe/source/CPU scope. No external config field was added.
- During a future authorized attempt the existing watchdog checks current CPU scope
  approximately once per second, alongside unchanged health/STOP/host monitoring.
  It forces a fresh CPU check before and after artifact staging. Lost capability or
  changed scope aborts through existing kill/reap/cgroup cleanup and spends the attempt.
  This is a periodic check, not a real-time or hardware-fault guarantee.
- Controlled runtime verification and portable artifact inventory/handoff also
  recheck current guest compatibility. A portable artifact still needs new target
  validation on any later machine. This does not enable the disabled real executor;
  any future actual inference admission must freshly repeat compatibility checks
  and all then-required qualification/owner gates.

All previous 4GiB headroom, 3GiB child RAM, zero swap, 64 PIDs, one CPU/job, nice10,
7200s wall /5400s CPU, log caps and no-retry limits remain. CPU-read/check overhead
counts against the existing bounds; it has not been timed on the owner target and
is not permission to raise limits. Existing five-second/fifteen-second host heartbeat
and recorder collection cadence/independent observer checks are unchanged.

## Minimal owner validation commands — no build

Review this draft and verify the exact new head from the delivery report in a private
review checkout. Do not loosen permissions or alter the original source/runtime.
From that reviewed checkout:

```sh
git rev-parse HEAD
/usr/bin/python3 -B -m research.portable_runtime_036 cpu-check
/usr/bin/python3 -B -m unittest discover -s tests -p 'test_*038.py' -v &&
/usr/bin/python3 -B -m unittest discover -s tests -v
```

cpu-check reads all online vCPUs, not just the first. Exit0 means only that current
Linux CPU requirements passed. Retain its boot/kernel/online/eligible/per-CPU report
privately. Any refusal, unreadable field, absent feature or topology contradiction
means HOLD: no native autodetection, new probe, feature-policy relaxation, CPU/VM
setting change, installation or extra instruction enablement is authorized.
No Windows change or repeated host native measurement is required in this phase.
Do not start host supervision, observer services, prepare, approve, configure/build
or inference merely because cpu-check succeeds.

**Next owner decision:** review this evidence policy and actual all-vCPU cpu-check
output, then decide separately whether to authorize fresh preparation/qualification.
Build3 needs another explicit owner decision after new plan, genuine observer,
authenticated host session and qualification evidence are reviewed. It is not covered
by the consumed Build2 authorization. Existing package/system-library inventories
and config values may be reused only where genuine hashes remain compatible; use a
new job/config output, not an edited old plan or consumed approval. New supervisor/
profile hashes and F16C commands require fresh plan/qualification/session binding.

The historical Hotfix3 const proposal remains review-only, unapplied and unnecessary
for this chosen profile. Its old HOLD evidence is historical; this report does not
rewrite it into proof of native execution or direct register measurement.

## Offline verification and limitations

Tests use synthetic kernel/CPU/topology fixtures and harmless Python workers. They
cover missing F16C/AVX/state features on either CPU, heterogeneous/out-of-affinity
online CPUs, incomplete first-vCPU coverage, duplicates/malformed/oversized inputs,
unreadable interfaces, online/affinity races, unchanged one-flag scope and pin,
recipe/cache drift, stale/foreign/missing plan CPU scope, mandatory fresh measurement,
passive runtime admission and watchdog abort with direct-child reap. Existing tests
now carry explicitly synthetic CPU scope where they already injected other target
controls; no fixture is promoted to genuine owner evidence.

Actual offline results:

| Command | Result |
| --- | --- |
| `python -B -m unittest discover -s tests -p test_f16c_profile_038.py -v` | 21 PASS, 1.035s |
| `python -B -m unittest discover -s tests -p 'test_*038.py' -v` | 104 PASS, 3.278s |
| `python -B -m unittest discover -s tests -v` | Python 3.12.14: 839 PASS, 14.632s; no skips |
| `/usr/bin/python3 -B -m unittest discover -s tests -v` | Python 3.13.5: 839 PASS, 15.011s; no skips |
| Node paper /restore /market tests | 26 /14 /8 groups PASS |

Ten inherited SQLite unclosed-database ResourceWarnings remain unsuppressed in
Python 3.13. [Machine-readable evidence](evidence/f16c-profile-hotfix-038.json)
records the policy, source references, owner-vs-synthetic provenance and code hashes. No new target configure,
compilation, artifact, native numerical test or genuine inference result exists.
Physical hardware uncertainty remains unresolved. AEP Gate B/inference HOLD;
BUY AUTHORIZATION NONE. No package/model download/install, real Kraken/NTS request,
OS/VM setting or recorder/AEP/original source/model/strategy modification, ZUMERAVO
work, order, paid service, workflow dispatch, deployment or merge. NT$0.

STOP FOR OWNER AND BOSS AI REVIEW.
