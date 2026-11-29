"""Reviewed036 Linux CPU parser, no native feature probes."""
import os
import platform
from pathlib import Path
import re
from types import SimpleNamespace
from research.ffi_043.closure import need
p=SimpleNamespace(need=need)
CPU_REQUIRED=frozenset({'avx','avx2','fma','f16c','xsave'})
def cpu_ids(text):
    p.need(type(text) is str and len(text) <= 65536 and bool(re.fullmatch(r'[0-9]+(?:-[0-9]+)?(?:,[0-9]+(?:-[0-9]+)?)*', text.strip())), 'CPU_LIST_INVALID')
    result = set()
    for part in text.strip().split(','):
        ends = [int(x) for x in part.split('-')]; first, last = ends[0], ends[-1]
        p.need(0 <= first <= last <= 65535 and last-first < 4096, 'CPU_LIST_LIMIT')
        values = set(range(first, last+1)); p.need(not result & values, 'CPU_LIST_DUPLICATE')
        result.update(values); p.need(len(result) <= 4096, 'CPU_LIST_LIMIT')
    return result


def cpu_features(text, online, eligible):
    """Positive Linux kernel exposure, not CPUID/XGETBV or native execution proof."""
    p.need(type(text) is str and len(text.encode()) <= 1024**2, 'CPUINFO_LIMIT')
    p.need(online and eligible and eligible <= online, 'CPU_SCOPE_INVALID')
    records = {}
    for block in text.strip().split('\n\n'):
        fields = {}
        for line in block.splitlines():
            if ':' not in line: continue
            key, value = (x.strip() for x in line.split(':', 1))
            p.need(key not in fields, 'CPUINFO_DUPLICATE_FIELD'); fields[key] = value
        p.need('processor' in fields and re.fullmatch(r'[0-9]+',fields['processor']), 'CPUINFO_PROCESSOR_REQUIRED')
        number = int(fields['processor']); p.need(number not in records, 'CPUINFO_DUPLICATE_PROCESSOR')
        p.need('flags' in fields and CPU_REQUIRED <= set(fields['flags'].split()), 'F16C_GUEST_USABLE_FEATURES_HOLD')
        records[number] = sorted(CPU_REQUIRED)
    # Check all online CPUs, a conservative superset of the scheduler-eligible CPUs.
    p.need(set(records) == online, 'CPUINFO_ONLINE_MISMATCH')
    return [{'cpu': cpu, 'required_features': records[cpu]} for cpu in sorted(records)]


def compatibility():
    p.need(platform.system() == 'Linux' and platform.machine() == 'x86_64', 'LINUX_X86_64_REQUIRED')
    topology = Path('/sys/devices/system/cpu/online')
    first = cpu_ids(topology.read_text()); eligible = set(os.sched_getaffinity(0))
    with Path('/proc/cpuinfo').open() as source: text = source.read(1024**2+1)
    records = cpu_features(text, first, eligible)
    p.need(first == cpu_ids(topology.read_text()) and eligible == set(os.sched_getaffinity(0)), 'CPU_SCOPE_CHANGED_DURING_MEASUREMENT')
    return {'policy': 'linux-guest-kernel-f16c-038-v1', 'architecture': 'x86_64',
            'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
            'kernel_release': platform.release(), 'online_cpus': sorted(first), 'eligible_cpus': sorted(eligible),
            'cpus': records, 'execution_state_evidence': 'LINUX_KERNEL_ENABLED_FEATURES',
            'direct_xcr0_measurement': 'NOT_PERFORMED', 'real_instruction_execution': 'NOT_TESTED'}
