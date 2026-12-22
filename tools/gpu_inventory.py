#!/usr/bin/env python3
"""Read-only NVIDIA inventory for Windows/Linux; no network or credentials."""
import csv
import json
import subprocess
import sys

FIELDS = ("index", "uuid", "name", "memory.total", "memory.used", "utilization.gpu", "temperature.gpu", "power.draw")

def number(value):
    try:
        return float(value)
    except ValueError:
        return None

def parse(raw):
    devices = []
    for row in csv.reader(raw.splitlines(), skipinitialspace=True):
        if not row:
            continue
        if len(row) != len(FIELDS):
            raise ValueError("Unexpected nvidia-smi column count")
        idx, uuid, name, total, used, load, temp, power = map(str.strip, row)
        devices.append(dict(index=int(idx), uuid=uuid, name=name, total_mib=number(total),
                            used_mib=number(used), utilization_pct=number(load),
                            temperature_c=number(temp), power_w=number(power)))
    return devices

def main():
    if "--self-test" in sys.argv:
        rows = parse("0, GPU-a, RTX 3050, 6144, 1024, 10, 40, 35\n1, GPU-b, RTX 3050, 6144, 0, 0, 30, [N/A]")
        assert len(rows) == 2 and sum(x["total_mib"] for x in rows) == 12288
        assert rows[1]["power_w"] is None and parse("") == []
        print("Self-test passed")
        return 0
    try:
        result = subprocess.run(["nvidia-smi", "--query-gpu=" + ",".join(FIELDS),
                                 "--format=csv,noheader,nounits"], capture_output=True,
                                text=True, timeout=10, check=True)
        devices = parse(result.stdout)
        print(json.dumps({"status":"ok", "gpu_count":len(devices), "devices":devices,
                          "total_physical_vram_mib":sum(d["total_mib"] or 0 for d in devices)}, indent=2))
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status":"error", "error":str(exc), "devices":[]}))
        return 1

if __name__ == "__main__":
    sys.exit(main())
