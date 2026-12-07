# Small cloud-init and downloaded installation assets

GuacVM userdata contains per-lab configuration, secrets, a small standard-library
downloader and a pinned file/checksum plan. Frontend/API files, Markdown libraries,
Compose, certificate generation, systemd units and capture bootstrap are separate
Git files. The host derives their SHA256/size from its checkout and pins downloads
to that checkout's commit, never a moving `main` during installation. Deploy from
a clean, published checkout: local unpublished edits cannot be fetched by a guest.

Proxmox currently reads custom snippets with a 1 MiB maximum
([upstream implementation](https://github.com/proxmox/qemu-server/blob/master/src/PVE/QemuServer/Cloudinit.pm)).
Previously, file bodies were repeated in write_files and an embedded snapshot,
with another capture copy. Current full-selection userdata is approximately42 KiB,
including capture. The renderer refuses more than128 KiB; tests require the
current final plain and capture variants to stay below64 KiB.

The guest downloads up to four files concurrently with retry/backoff, reports
verified file counts, and verifies **every** asset before replacing files. Files
have bounded sizes and constrained destinations. A failure stops cloud-init
before application service startup and before the success/poweroff marker.
Only the selected lab identifier is rendered into the verified Compose template.
Installation credentials stay in root-only userdata; capture SSH keys are never
placed in public Git files. Normal OVS does not run the optional capture module.

Static bootstrap files live in `GUACVM/bootstrap/`; `destinations.json` records
their target/mode. API Python dependencies are collected together. The downloaded
`capture/first_boot.py` runs the existing capture setup with private per-lab state
passed through a small root-only loader. Docker images and OS packages still use
their normal installation paths; this is not an offline installation.

## Recover the specific pre-boot size failure

For an installer-created GuacVM whose `qm start` failed with “file … too long”,
update the host checkout and regenerate the existing stopped VM's snippet:

```bash
cd /root/eud-cyber
git pull --ff-only
python3 INSTALLFILES/GUACVM/repair_snippet.py --lab 1 --vmid 1001
qm start 1001
```

The helper checks the VM name, stopped status, exact snippet identity, saved
installation manifest and optional capture ownership. It preserves the selected
components, backs up the old snippet, rewrites it atomically and updates the
cloud-init drive. It does not delete/create/start VMs or alter NICs/IPs. Use this
only for the pre-first-boot failure, not to rerun cloud-init on an established VM.
After successful first boot the VM powers off; start it again. The interrupted
installer does not automatically resume its snapshot step. Fresh Single/Big/Mini
installations continue through their usual health/snapshot flow.
