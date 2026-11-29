# CODEX 038 Hotfix 3 — pinned x86 compatibility review

2026-11-29 Asia/Taipei. Issue #71; existing Draft PR #72.
Parent: `11f5834591227dea70b3e1f17f9cebb9853b5d5e`.
PR #70 preserved at `4f5cbd8dbeceee05017126b1f11071ee6d06e7d6`.
[Exact owner authorization](https://github.com/tazmanked-bot/boss-trader-lab/issues/71#issuecomment-7248870527).

## Decision: HOLD on a production correction

The defect is supported by immutable source and the owner's compiler diagnostics.
No safe production correction was activated: F16C host/guest/OS evidence is absent;
GGML_CPU_REPACK OFF does not exclude the faulty translation unit; and a const patch
would change the current pristine-Git export verification contract. The comment says, "if changing pinned upstream revision or source trust boundary is necessary, present proposal and HOLD that change for separate owner review rather than silently repin."
Current source_inventory/revalidate authenticate pristine Git copies; accepting a
different derived hash would extend that contract. This review treats that extension
as the trust-boundary change covered by the owner's condition.
The approved fallback is therefore delivered: concrete alternatives, an exact local
review-only diff with before/after hashes, bounded synthetic regressions and minimal
read-only evidence commands. This does **not** claim the build defect is fixed.

All research runtime files, recipe flags, source pin and source verification are
byte-for-byte unchanged from Hotfix 2. No derived export or production patch applier
was implemented. No profile, admission, warning, namespace, observer, host-session,
ELF/library/artifact, resource, one-shot or owner-approval safeguard was relaxed.
No real upstream configure/build/inference was executed. NT$0.

## Verified source diagnosis and official-fix search

The pin is commit `0978a6e9022fb9bd6874b86154ee304e81929b9f`, tree
`5e472b707005dec79feedd0942c3814fb88b9a6d`.
[x86 repack.cpp](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/src/ggml-cpu/arch/x86/repack.cpp#L27)
was obtained through the GitHub connector. Its full-file Git blob independently
matches `af1cebad131d17118c26634faccb9a6e0c08a6f9` (665038 UTF-8 bytes).
[Evidence and all reviewed call sites](evidence/x86-compatibility-hotfix-038.json)
record immutable source references, CPU branches, search scope and provenance.

The official path history returned ten commits back through the architecture split.
Its latest file change is
[`78d550b541a12eb473f1bca4cf9ac6920ebdb42b`](https://github.com/ggml-org/llama.cpp/commit/78d550b541a12eb473f1bca4cf9ac6920ebdb42b),
parent `4efd326e7107f3c6a84d23455ac620e7220079ec`.
That diff moves a changemask declaration into its use branch; it changes no const
signature or dependency. The file at that commit is byte-identical to our pin, so
this official fix is already included and cannot resolve the reported error.
Targeted PR searches for the exact helper and const/repack titles found no verified
const-correctness fix. This bounded search does not certify that no other unindexed
or unrelated-path proposal exists. No replacement revision was selected or repinned.

[Historical issue #12164](https://github.com/ggml-org/llama.cpp/issues/12164) describes
similar helper signatures and suggests const parameters. It is a user report, with
outdated/misleading architecture descriptions and unrelated modifications; it is
**not an official upstream fix commit**. Those unrelated include/compiler-flag edits
were not adopted. The candidate here is explicitly local, not an upstream-backed
cherry-pick or a verified fix for the entire target build.

### Reachable branches, helpers and calls

- `GGML_NATIVE=OFF`, AVX/AVX2/FMA ON, `GGML_F16C=OFF` is the deliberate current
  profile. The GCC/Linux CMake path adds `-mf16c` only when GGML_F16C is ON
  ([CPU CMake:343–370](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/src/ggml-cpu/CMakeLists.txt#L343)).
  An AVX2/FMA-capable model name does not establish guest-exposed F16C or OS state.
- [repack.cpp:27–105](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/src/ggml-cpu/arch/x86/repack.cpp#L27)
  selects intrinsic conversion under __F16C__, and mutable-pointer software-load
  helpers otherwise. Their bodies only read the pointed-to half values. Reviewed
  related headers define both ggml_half and ggml_fp16_t as uint16_t on this CPU path.
- The three AVX helpers are ordinary load (line67), repeated load (76), rearranged
  load (86). The adjacent AVX512 paired-load helper (39) takes two mutable pointers;
  its by-value repeat helper (52) needs no pointer const correction. AVX512 remains
  OFF; reviewing that branch does not enable it.
- All active macro uses were catalogued: 12 ordinary AVX loads, 2 repeated AVX loads,
  3 rearranged AVX loads, 10 AVX512 paired loads and 2 AVX512 by-value repeat loads.
  Two inline comments mentioning repeat macros are excluded. The reported call
  lines 583,1258,1429,1527,1776 are included; templates can instantiate a site more
  than once. Cataloguing sites is not native compilation or a model evaluation.
- The non-F16C repeat macro ignores loadMask, explaining the reported unused-mask
  warning. The local const proposal leaves the warning and macro bodies unchanged.
  No -fpermissive, const_cast or broad suppression is proposed.
- [CPU CMake:281–286](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/src/ggml-cpu/CMakeLists.txt#L281)
  includes x86/repack.cpp independently of GGML_CPU_REPACK.
  [Lines626–628](https://github.com/ggml-org/llama.cpp/blob/0978a6e9022fb9bd6874b86154ee304e81929b9f/ggml/src/ggml-cpu/CMakeLists.txt#L626)
  only add GGML_USE_CPU_REPACK; that symbol never guards the x86 translation unit.
  It controls runtime repack registration in ggml-cpu.cpp instead. Switching that
  option OFF cannot be represented as a supported compile-error fix.

## Concrete alternatives for owner decision

| Alternative | Evidence and limitations | Current decision |
| --- | --- | --- |
| Explicit F16C profile | Would bypass these non-F16C helper definitions while preserving pristine source. Needs verified physical host AND guest CPUID/OS AVX state, reviewed fixed profile, exact cache/compile flags, artifact checks and later numerical validation. No native autodetection or extra feature bundle. None of that capability evidence was supplied. | HOLD; do not turn it ON now. |
| Derived immutable source, const parameters | Local review-only diff changes four signatures / five pointer qualifiers, including the adjacent currently disabled AVX512 paired helper. Arithmetic/loop bodies are unchanged. Could preserve software conversion and instruction requirements. Numerical behavior and successful native build are unverified; no official fix commit was established. | Preferred source-level proposal for independent review if F16C cannot be justified; production application and source-contract extension HOLD. |
| GGML_CPU_REPACK OFF | Pinned CMake still compiles the faulty x86 translation unit. | Reject as a claimed fix. |
| Disable AVX/AVX2 or switch toolchain | Broader changes to kernels, compatibility and performance; no supported minimal correction or numerical evidence established here. | HOLD; no automatic fallback or compiler replacement. |
| Repin upstream | Latest reviewed file already equals the pin; no immutable const-fix revision/dependency set was established. | HOLD; no blind repin. |

### Review-only candidate and exact hashes

[Local candidate diff](proposals/038-repack-const-candidate.diff) is an artifact for
review, not applied code. [Metadata](../tests/fixtures/cpu_profile_038/candidate.json)
identifies the source base, transformations, excerpt/full-file hashes and provenance.
The actual original owner source, failed export, plan and logs were not accessed or
modified. The candidate after-image was computed in memory from the fetched source;
it was not configured, compiled, installed or admitted.

| Full x86/repack.cpp identity | SHA-256 |
| --- | --- |
| Pinned before | `c69735f83caf854172cac78eed2cbc022ef81c077e5f6aca55a49d3404a02331` |
| Proposed after | `560e9ab354e5f4f64672fa2ec31bc29d1817fd3c4e566bd408fd51d44000a92e` |
| Diff artifact | `686f850d6e3523330dc0bff7c3eb71af80e4b0ba9f58abba618a5d847924c609` |

After-image Git blob would be `56204f6b823cdb1a4e109af6d05f3e811dfebab7`, not the
pinned tree's blob. This distinction is why editing an export/manifest in place is
not authorized. Current revalidation rejects such altered exported bytes; a negative
regression exercises that real hash check with synthetic surrounding dependencies.

If separately authorized, a future derived-export implementation must:

1. Verify the unchanged base commit/tree and every original blob, and make a new
   private export without writing the original, old export or consumed job.
2. Check exact full-file BEFORE hash/path, exact unique contexts and complete patch
   bytes; reject drift, symlinks, partial/repeated application or unknown patches.
   Apply only to that fresh owned copy and verify exact full-file AFTER hash.
3. Introduce an explicitly reviewed derived-source identity: retain base provenance,
   bind patch bytes/hash, before/after hashes and full derived manifest in a new
   plan/version and qualification/approval digest. Never claim modified bytes are
   pristine upstream, edit old manifests to pass, or bypass the current hash refusal.
4. Bind those exact derived bytes throughout source checks, read-only mounts,
   configure/build/artifact provenance, rollback ownership, same observer/host
   session, one-shot authorization and cleanup. No runtime/header/model semantics
   should change silently; review the disabled AVX512 hunk's necessity explicitly.

This future production path is **not implemented or approved here**. The in-memory
fixture transform in tests illustrates hash/context rejection only on a 109-line
excerpt; it is not a full-source patch engine, C++ type checker, numerical test or
admission authority. Original upstream MIT attribution accompanies the excerpt.

## Owner-reported actual Build2 evidence

The latest comment reports 800/800 local tests after private-worktree permission
correction; new 16/16 qualification, four authenticated heartbeats/16s and explicit
same-session one-shot approval. Configure exit0, 1571 bytes /0.9006s passed warning
and cache checks. Actual llama-cli build failed exit2, 18791 bytes /95.261s; total
96.239s, child reaped and cgroup empty. Compiler failure matches the pinned source;
there is no supporting OOM/watchdog-failure evidence, but no independent resource
telemetry was provided to prove absence of every other problem.

Consumed plan: `d7d479803651c99e352ce2336a1b3448cd7b007dad11989dc7983686f64d5c0c`.
Owner reports host STOP and temporary observer stop. Preserve all consumed attempt,
logs, STOP and approval evidence. Do not resume it, restart admission, delete markers,
edit the failed export, or reuse its qualification. These are historical owner
measurements, not measurements made by Codex or a current healthy-session claim.

## Minimal next owner commands: read-only evidence only

First review this draft and verify the exact new report head in a private checkout;
retain umask077 for new private files. Run offline tests from that checkout:

```sh
git rev-parse HEAD
/usr/bin/python3 -B -m unittest discover -s tests -p 'test_*038.py' -v &&
/usr/bin/python3 -B -m unittest discover -s tests -v
```

If evaluating the F16C alternative, obtain guest kernel-exposed feature evidence
without running an instruction probe, compiler, model or network request:

```sh
/usr/bin/python3 -B - <<'PY'
from pathlib import Path
import json,platform
wanted={'avx','avx2','fma','f16c','xsave'}
records=[]
for block in Path('/proc/cpuinfo').read_text().split('\n\n'):
    row=dict(line.split(':',1) for line in block.splitlines() if ':' in line)
    row={k.strip():v.strip() for k,v in row.items()}
    if 'processor' in row:
        flags=set(row.get('flags','').split())
        records.append({'cpu':row['processor'],'exposed':sorted(wanted&flags),'missing':sorted(wanted-flags)})
print(json.dumps({'machine':platform.machine(),'guest_kernel_report_only':records,
                  'physical_host':'UNVERIFIED','XGETBV_XCR0':'NOT_MEASURED',
                  'F16C_profile_change':'HOLD','build_authorization':'NONE'},indent=2))
PY
```

On Windows, use only the existing verified Hotfix1 helper and VBoxManage in the
already approved PowerShell session. `$Task` and `$VBox` must refer to those existing
reviewed paths, not newly downloaded tools. This read-only bounded command does not
start a host heartbeat or change the VM:

```powershell
. "$Task\HostProbe038.ps1" -ProbeLibraryOnly
Invoke-Bounded038 $VBox @('list','hostcpuids') 2000 65536 'HOST_CPUID'
```

Keep outputs private and return relevant feature fields with exact tool/host/guest
identity for review. Unsupported command, timeout, missing/malformed data is HOLD;
do not enlarge its bounds or install a replacement tool. CPUID leaf1 ECX bits26/27/
28/29 represent XSAVE/OSXSAVE/AVX/F16C and bit12 FMA; leaf7 EBX bit5 represents AVX2.
An existing VirtualBox host report plus Linux flags are useful evidence, but neither
a Ryzen model name nor a synthetic fixture proves XCR0 XMM/YMM bits1+2 on both OSes.
No verified host/guest XGETBV capture exists here. If no already trusted read-only
method supplies it, retain HOLD and review the derived-source proposal instead;
no new native binding, executable, installation or OS/VM setting change is requested.

**Smallest owner decision:** review whether to authorize a separately bound derived
export/const-correction implementation, or first provide capability evidence for an
explicit F16C-only profile review. Neither choice authorizes Build3 yet. Build3 would
need a new immutable job/plan, fresh genuine observer and authenticated host session,
fresh qualification and separate explicit owner one-shot authorization. No prepare,
approve, build, heartbeat/service restart or inference command is issued here.

## Offline regression evidence

New tests validate the review-only proposal's exact hash/context scope and corrupt,
partial, repeated and wrong-output refusals; all helper/call/branch evidence; lack
of an effective REPACK-off exclusion; unchanged profile/recipe/cache/source pin;
negative feature/recipe/repin/derived-export checks; plan digest invalidation and
unchanged limits/HOLD gates. Surrounding source/health/tools in the export-hash test
are synthetic. These tests cannot establish C++ compilation, native CPU execution,
full-file patch deployment, model correctness, throughput or physical host safety.

Actual Codex Linux results (no compiler/instruction probe or target execution):

| Command | Result |
| --- | --- |
| `python -B -m unittest discover -s tests -p test_x86_compatibility_038.py -v` | 18 PASS, 0.007s |
| `python -B -m unittest discover -s tests -p 'test_*038.py' -v` | 83 PASS, 1.439s |
| `python -B -m unittest discover -s tests -v` | Python 3.12.14: 818 PASS, 14.261s; no skips |
| `/usr/bin/python3 -B -m unittest discover -s tests -v` | Python 3.13.5: 818 PASS, 14.143s; no skips |
| Node paper /restore /market tests | 26 /14 /8 groups PASS |

Ten inherited SQLite unclosed-database ResourceWarnings remain unsuppressed on
Python 3.13. Production research files were compared byte-for-byte with the
Hotfix 2 baseline and remain unchanged. Passing tests do not establish that the
production build defect is corrected. Genuine inference
and AEP Gate B HOLD; BUY AUTHORIZATION NONE. All existing resource limits,
containment, warning refusals, one-shot policy and session binding remain unchanged.
No original source/model/AEP/recorder or ZUMERAVO changes, package/model download or
installation, real configure/build/inference, system settings change, order, paid
service, workflow dispatch, merge or deployment. NT$0.

STOP FOR OWNER AND BOSS AI REVIEW.
