"""Reconcile only CyberLab-owned OVS mirrors, including after VM/host restarts."""
import argparse
import json
import re
import subprocess
import time


def ovs(*args):
    return subprocess.run(["ovs-vsctl", "--timeout=10", *map(str, args)],
                          check=True, capture_output=True, text=True, timeout=15).stdout.strip()


def named_mirrors(name):
    result = json.loads(ovs("--format=json", "--columns=_uuid", "find", "Mirror", "name=" + name))
    return [row[0][1] for row in result["data"]]


def valid_vm(lab, vmid):
    try:
        source = subprocess.run(['qm', 'config', str(vmid)], check=True,
                                capture_output=True, text=True, timeout=15).stdout
    except subprocess.CalledProcessError:
        return False
    fields = dict(line.split(': ', 1) for line in source.splitlines() if ': ' in line)
    if fields.get('name', '').lower() != f'lab{lab}-securityonion':
        return False
    for index, suffix in ((1, 'lan1'), (2, 'lan2')):
        if not re.search(r'(?:^|,)bridge=' + f'lab{lab}_{suffix}' + r'(?:,|$)', fields.get(f'net{index}', '')):
            return False
    return True


def reconcile(lab, vmid, required=False):
    ready = True
    identity_ok = valid_vm(lab, vmid)
    for index, suffix in ((1, "lan1"), (2, "lan2")):
        bridge = f"lab{lab}_{suffix}"
        port = f"tap{vmid}i{index}"
        name = f"cyberlab-so-lab{lab}-{suffix}"
        try:
            actual_bridge = ovs("port-to-br", port) if identity_ok else None
        except subprocess.CalledProcessError:
            actual_bridge = None
        existing = named_mirrors(name)
        if actual_bridge != bridge:
            ready = False
            for uuid in existing:
                ovs("--if-exists", "remove", "Bridge", bridge, "mirrors", uuid,
                    "--", "--if-exists", "destroy", "Mirror", uuid)
            continue
        port_uuid = ovs("get", "Port", port, "_uuid")
        # Fast no-op preserves UUIDs and avoids writes every polling interval.
        if len(existing) == 1:
            output = ovs("get", "Mirror", existing[0], "output_port")
            selected = ovs("get", "Mirror", existing[0], "select_all")
            if output == port_uuid and selected == "true":
                continue
        transaction = []
        for uuid in existing:
            transaction += ["--", "remove", "Bridge", bridge, "mirrors", uuid,
                            "--", "destroy", "Mirror", uuid]
        transaction += ["--", "--id=@sensor", "get", "Port", port,
                        "--", "--id=@mirror", "create", "Mirror", "name=" + name,
                        "select_all=true", "output_port=@sensor",
                        "--", "add", "Bridge", bridge, "mirrors", "@mirror"]
        ovs(*transaction)
    if required and not ready:
        raise RuntimeError("Security Onion sensor ports are not ready on both lab bridges")
    return ready


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=int)
    parser.add_argument("vmid", type=int)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.lab <= 16 or not args.lab * 1000 <= args.vmid < (args.lab + 1) * 1000:
        parser.error("VMID must be inside the selected lab range")
    if args.once:
        reconcile(args.lab, args.vmid, required=True)
        return
    while True:
        try:
            reconcile(args.lab, args.vmid)
        except (subprocess.SubprocessError, ValueError, RuntimeError) as exc:
            print(f"Security Onion mirror reconciliation: {exc}", flush=True)
        time.sleep(5)


if __name__ == "__main__":
    main()
