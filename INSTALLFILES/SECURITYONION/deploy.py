"""Restore a prepared standalone appliance; all host commands use argv arrays."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent


def command(*args, timeout=120):
    return subprocess.run(list(map(str, args)), check=True, capture_output=True,
                          text=True, timeout=timeout).stdout


def image_config(path):
    try:
        config = json.loads(Path(path).read_text())
    except FileNotFoundError as exc:
        raise ValueError('Security Onion-image mangler. Vælg image-kilde i starten af install.sh, '
                         'eller registrer et klargjort image som beskrevet i SECURITYONION/README.md.') from exc
    if not isinstance(config, dict) or config.get("schema") != 1:
        raise ValueError("Security Onion image manifest must have schema=1")
    for key in ("image_id", "version"):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", str(config.get(key, ""))):
            raise ValueError("Invalid manifest field: " + key)
    archive = Path(config.get("backup", ""))
    if not archive.is_absolute() or not str(archive).endswith(".vma.zst") or not archive.is_file():
        raise ValueError("Manifest backup must name an existing absolute .vma.zst path")
    expected = config.get("sha256", "")
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("Manifest requires a lowercase SHA256 digest")
    digest = hashlib.sha256()
    with archive.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != expected:
        raise ValueError("Security Onion backup checksum mismatch; no VM restored")
    return config


def resources(env):
    cpu = env.get("SECURITYONION_CPU", "8")
    memory = env.get("SECURITYONION_MEM", "32768")
    disk = env.get("SECURITYONION_HDD", "64G")
    if not all(re.fullmatch(r"[1-9][0-9]*", v) for v in (cpu, memory)):
        raise ValueError("Invalid Security Onion CPU/RAM")
    if int(cpu) < 4 or int(memory) < 24576:
        raise ValueError("Standalone Security Onion requires >=4 vCPU and >=24576 MiB RAM")
    if not re.fullmatch(r"[1-9][0-9]*[GMT]", disk):
        raise ValueError("Invalid Security Onion additional disk capacity")
    return cpu, memory, disk


def allocate(guests, lab):
    if not isinstance(guests, list) or any(not isinstance(g, dict) for g in guests):
        raise ValueError("Invalid cluster inventory")
    name = f"lab{lab}-securityonion"
    if any(str(g.get("name", "")).lower() == name or
           str(g.get("name", "")).lower().startswith(name + "-") for g in guests):
        raise ValueError("Security Onion already exists in this lab; no VM restored")
    used = {int(g["vmid"]) for g in guests if "vmid" in g}
    for vmid in range(lab * 1000, (lab + 1) * 1000):
        if vmid not in used:
            return vmid
    raise ValueError("No free VMID in this lab")


def guest(vmid, *args):
    result = json.loads(command("qm", "guest", "exec", vmid, "--", *args, timeout=180))
    if result.get("exited") not in (1, True) or result.get("exitcode") != 0:
        raise ValueError("Guest check did not complete successfully")
    return result.get("out-data", "")


def wait_health(vmid, config, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            marker = json.loads(guest(vmid, "/usr/bin/cat", "/etc/cyberlab/securityonion-image.json"))
            if marker != {"schema": 1, "image_id": config["image_id"], "version": config["version"]}:
                raise RuntimeError("Guest image identity differs from manifest")
            cloud = json.loads(guest(vmid, '/usr/bin/cloud-init', 'status', '--format', 'json'))
            if cloud.get('status') != 'done':
                raise ValueError('Security Onion userdata has not completed')
            guest(vmid, "/usr/local/sbin/cyberlab-securityonion-health")
            return
        except (subprocess.SubprocessError, ValueError):
            time.sleep(5)
    raise RuntimeError(f"Security Onion VM {vmid} did not become healthy; no ready snapshot created")


def mac():
    return "02:" + ":".join(f"{b:02x}" for b in secrets.token_bytes(5))


def userdata(config):
    source = (HERE / 'SECURITYONION_userdata.yaml').read_text()
    for token, key in (('__IMAGE_ID__', 'image_id'), ('__VERSION__', 'version')):
        value = config[key]
        if source.count(token) != 1 or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,79}', value):
            raise ValueError('Invalid Security Onion userdata field: ' + key)
        source = source.replace(token, value)
    return source


def write_userdata(storage, lab, source):
    filename = f'SECURITYONION_userdata_lab{lab}.yaml'
    destination = Path(command('pvesm', 'path', f'{storage}:snippets/{filename}').strip())
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=destination.parent, prefix='.securityonion-')
    try:
        with os.fdopen(fd, 'w') as stream:
            stream.write(source)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)
    finally:
        if os.path.exists(temporary): os.unlink(temporary)
    return f'{storage}:snippets/{filename}'


# Executed inside GUACVM by Guest Agent. Preserve the complete existing plan and
# credentials; its normal reconciler respects manually edited connections.
PORTAL_UPDATE = '''
import base64, fcntl, json, os, pathlib, sys, tempfile
path = pathlib.Path(sys.argv[3])
lock = path.with_name('securityonion-manifest.lock')
with lock.open('a') as guard:
    fcntl.flock(guard, fcntl.LOCK_EX)
    plan = json.loads(path.read_text())
    if plan.get('version') != 1 or plan.get('lab') != int(sys.argv[2]):
        raise RuntimeError('GUACVM manifest version/lab mismatch')
    profile = json.loads(base64.b64decode(sys.argv[1]))
    if 'SECURITYONION' not in plan['components']:
        plan['components'].append('SECURITYONION')
        plan['profiles'].append(profile)
    elif not any(p.get('component') == 'SECURITYONION' for p in plan['profiles']):
        raise RuntimeError('Existing Security Onion profile is inconsistent')
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix='.securityonion-')
    try:
        with os.fdopen(fd, 'w') as stream:
            os.fchmod(stream.fileno(), path.stat().st_mode & 0o777)
            stream.write(json.dumps(plan) + '\\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary): os.unlink(temporary)
'''


def register_portal(guests, lab):
    portals = [g for g in guests if str(g.get('name', '')).lower() == f'lab{lab}-guacvm']
    if not portals:
        print('No GUACVM in this lab; Security Onion is available directly on OOBM.', flush=True)
        return
    if len(portals) != 1:
        raise ValueError('Ambiguous GUACVM inventory')
    profile = base64.b64encode((HERE / 'connections.json').read_bytes()).decode('ascii')
    deadline = time.monotonic() + 600
    while time.monotonic() < deadline:
        try:
            guest(portals[0]['vmid'], '/usr/bin/python3', '-c', PORTAL_UPDATE, profile, str(lab),
                  '/opt/guacamole/data/installation-manifest.json')
            print('Security Onion HTTPS added to the existing GUACVM installation plan.', flush=True)
            return
        except (subprocess.SubprocessError, ValueError):
            time.sleep(5)
    raise RuntimeError('GUACVM manifest could not be updated; inspect Guest Agent and portal version')


def install_mirror_service(lab, vmid):
    target = Path("/usr/local/lib/cyberlab/securityonion")
    target.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "mirror.py", target / "mirror.py")
    service = Path(f"/etc/systemd/system/cyberlab-securityonion-lab{lab}.service")
    if service.exists():
        raise ValueError("A mirror service already exists for this lab; inspect it before retrying")
    service.write_text(
        "[Unit]\nDescription=CyberLab Security Onion traffic mirrors\n"
        "After=openvswitch-switch.service pve-guests.service\n"
        "[Service]\nType=simple\n"
        f"ExecStart=/usr/bin/python3 {target}/mirror.py {lab} {vmid}\n"
        "Restart=on-failure\nRestartSec=5\n"
        "[Install]\nWantedBy=multi-user.target\n")
    command("systemctl", "daemon-reload")
    command("systemctl", "enable", service.name)


def deploy(lab, env):
    cpu, memory, disk = resources(env)
    config = image_config(env.get("SECURITYONION_CONFIG", "/etc/cyberlab/securityonion.json"))
    seed = userdata(config)
    timeout = int(env.get("SECURITYONION_BOOT_TIMEOUT", "1800"))
    if not 60 <= timeout <= 14400:
        raise ValueError("SECURITYONION_BOOT_TIMEOUT must be 60-14400 seconds")
    for tool in ("qm", "qmrestore", "pvesh", "pvesm", "ovs-vsctl", "systemctl"):
        if not shutil.which(tool):
            raise ValueError("Missing host tool: " + tool)
    guests = json.loads(command("pvesh", "get", "/cluster/resources", "--type", "vm", "--output-format", "json"))
    vmid = allocate(guests, lab)
    storage = env.get("LVM", "local-lvm")
    stores = json.loads(command("pvesm", "status", "--content", "images", "--output-format", "json"))
    if not any(s.get("storage") == storage and s.get("active") == 1 for s in stores):
        raise ValueError("Selected disk storage is unavailable")
    snippet_storage = env.get('LOCAL', 'local')
    snippets = json.loads(command('pvesm', 'status', '--content', 'snippets', '--output-format', 'json'))
    if not any(s.get('storage') == snippet_storage and s.get('active') == 1 for s in snippets):
        raise ValueError('Selected snippet storage is unavailable')
    for suffix in ("oobm", "lan1", "lan2"):
        command("ovs-vsctl", "br-exists", f"lab{lab}_{suffix}")
    service = Path(f"/etc/systemd/system/cyberlab-securityonion-lab{lab}.service")
    if service.exists():
        raise ValueError("Mirror service already exists for this lab")
    print(f"Restoring verified Security Onion {config['version']} into lab{lab}, VMID {vmid}", flush=True)
    # Restore stopped. --unique regenerates MAC addresses from the backup.
    command("qmrestore", config["backup"], vmid, "--storage", storage, "--unique", "1", timeout=7200)
    restored = command("qm", "config", vmid)
    fields = dict(line.split(": ", 1) for line in restored.splitlines() if ": " in line)
    # The image contract prohibits additional NICs/disks, cloud-init and hook scripts.
    if any(re.fullmatch(r"net[0-9]+", key) and key not in {"net0", "net1", "net2"} for key in fields):
        raise ValueError("Image has unexpected NICs; restored VM remains stopped")
    disks = [k for k in fields if re.fullmatch(r"(?:scsi|sata|ide|virtio)[0-9]+", k)]
    if disks != ["scsi0"] or "hookscript" in fields:
        raise ValueError("Image must have exactly scsi0 and no hookscript; VM remains stopped")
    size = re.search(r"(?:^|,)size=(\d+)([GMT])(?:,|$)", fields["scsi0"])
    if not size or int(size[1]) * {"M": 1/1024, "G": 1, "T": 1024}[size[2]] < 200:
        raise ValueError("Prepared image disk must be at least 200 GiB")
    command("qm", "set", vmid, "--name", f"lab{lab}-SECURITYONION", "--cores", cpu,
            "--sockets", "1", "--memory", memory, "--balloon", "0", "--cpu", "host",
            "--agent", "enabled=1", "--onboot", "1", "--boot", "order=scsi0",
            "--net0", f"virtio={mac()},bridge=lab{lab}_oobm",
            "--net1", f"virtio={mac()},bridge=lab{lab}_lan1",
            "--net2", f"virtio={mac()},bridge=lab{lab}_lan2")
    snippet = write_userdata(snippet_storage, lab, seed)
    command('qm', 'set', vmid, '--ide2', f'{storage}:cloudinit', '--citype', 'nocloud',
            '--ciupgrade', '0', '--cicustom', 'user=' + snippet)
    command("qm", "disk", "resize", vmid, "scsi0", "+" + disk)
    command("qm", "start", vmid)
    wait_health(vmid, config, timeout)
    install_mirror_service(lab, vmid)
    command(sys.executable, HERE / "mirror.py", lab, vmid, "--once")
    command("systemctl", "start", f"cyberlab-securityonion-lab{lab}.service")
    register_portal(guests, lab)
    # A snapshot is a readiness checkpoint, never evidence just of successful restore.
    command("qm", "snapshot", vmid, "cyberlab-ready", "--description", "Security Onion healthy; LAN1/LAN2 mirrors configured", timeout=600)
    print(f"Security Onion ready: lab{lab}, VMID {vmid}, https://172.20.0.30 (via lab OOBM)", flush=True)


def main():
    import fcntl
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=int)
    parser.add_argument("--preflight", action="store_true", help="Validate image and resources only")
    args = parser.parse_args()
    if not 1 <= args.lab <= 16:
        parser.error("lab must be 1-16")
    if args.preflight:
        from image_source import resolve
        resources(os.environ)
        userdata(image_config(resolve(os.environ)))
        return
    if os.geteuid() != 0:
        parser.error("Run as root on Proxmox")
    from image_source import resolve
    os.environ['SECURITYONION_CONFIG'] = resolve(os.environ)
    logs = HERE.parent / "LOGS"
    logs.mkdir(exist_ok=True)
    with (logs / f"SECURITYONION_lab{args.lab}.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        deploy(args.lab, os.environ)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Security Onion deployment failed: {exc}. Existing VMs are never removed.", file=sys.stderr)
        sys.exit(1)
