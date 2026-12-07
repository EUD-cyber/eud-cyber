# Least privilege: a constrained Linux maintenance action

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
   collection is configured, trace the events as in [the log-chain exercise](../WAZUH-LOG-CHAIN/README.md).
6. Explain what the test proves and what further review would be needed before
   using the policy outside a disposable lab.

Deliver a permission matrix, sanitized policy/wrapper, log evidence and rollback
steps. Remove only your dedicated sudoers entry/wrapper and exercise account,
validate sudoers again, and verify the original administrator still works.

Inspired by [IU least-privilege exercise](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-4/dag-3/opgaver.md).
CyberLab uses a constrained-action design rather than assuming unrestricted
root execution of a scanning tool establishes least privilege.
