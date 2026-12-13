# DEFSEC-003.02 · Least privilege: a constrained Linux maintenance action

**Exercise code:** DEFSEC-003.02 · **Difficulty:** 02 — Easy / medium.

## Lab requirements

- One assigned Ubuntu guest: AppSrv01 or VulnSrv02; GuacVM/guest-console access.
- Prepare the exercise files, accounts or earlier evidence stated below. These Linux tasks do not require a Windows VM or a Wazuh deployment.

## CyberLab preparation

### Required components and network

One assigned Ubuntu guest such as AppSrv01 or VulnSrv02, accessible through GuacVM/console. No extra VM, Docker stack or internet download is required for basic permission/file tasks. Use an administrative recovery session and a separate unprivileged exercise identity where specified.

### Setup before starting

Check `hostname`, `cat /etc/os-release`, `date -u`, `command -v python3`, `command -v sudo` and available disk. Create only a uniquely named exercise directory/account. For Wazuh evidence additionally complete the Wazuh log-chain setup first; do not assume local sudo records are already ingested.

### Ready check and reset

Verify the original account access and the exact file/service baseline before changing permissions. Keep management unaffected and use visudo for sudoers edits. Package/image/report extensions require the explicit manual tools described in that exercise. Remove only dedicated exercise accounts/rules/files after exporting evidence.

Use a disposable Ubuntu/Kali lab VM with a working administrator session and a
snapshot. Keep the administrator session open. Do not change the standard lab
account's sudo access or assume a broad executable allow-list is safe.

1. Create a separate unprivileged exercise account. Demonstrate that it cannot
   perform your chosen harmless administrative check.
2. Choose a narrow action, such as reading one selected service's status through
   a root-owned wrapper with fixed arguments. Review whether the command has
   shell escapes, editable scripts, arbitrary paths or environment options.
3. Write a dedicated sudoers.d entry using `visudo` and validate syntax before
   testing. Do not grant a general shell, an editor or unrestricted tool arguments.
4. From the exercise account test the allowed action, an alternative command,
   altered arguments and an unexpected target. Record successes and rejections.
5. Find the corresponding sudo records in the actual auth log/journal. If Wazuh
   collection is configured, trace the events as in [the log-chain exercise](../../LOG/LOG-004.02/README.md).
6. Explain what the test proves and what further review would be needed before
   using the policy outside a disposable lab.

Deliver a permission matrix, sanitized policy/wrapper, log evidence and rollback
steps. Remove only your dedicated sudoers entry/wrapper and exercise account,
validate sudoers again, and verify the original administrator still works.

Inspired by [IU least-privilege exercise](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-3/opgaver.md).
CyberLab uses a constrained-action design rather than assuming unrestricted
root execution of a scanning tool establishes least privilege.
