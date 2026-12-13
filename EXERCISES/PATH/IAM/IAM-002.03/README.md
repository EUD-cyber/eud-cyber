# IAM-002.03 · LDAP user lifecycle through RADIUS

**Exercise code:** IAM-002.03 · **Difficulty:** 03 — Medium.

## Lab requirements

- AppSrv01 with the RADIUS/LDAP Docker/Compose project; OPNsense as the configured test client. OPNsense; OVS or SONiC with the required lab LANs.
- Start RADIUS/LDAP and create the test users. Kali with ldap-utils/freeradius-utils is optional for the CLI tests.

## CyberLab preparation

### Required components and network

OPNsense, GuacVM and AppSrv01 (default LAN192.168.2.25); Kali is useful for client/log tests. Permit the actual RADIUS client source to UDP1812 and only required directory access. UDP1813 is accounting, not proof it is configured.

### Setup before starting

Inspect `/opt/radius` and keep its Compose file, freeradius/ and ldap/ directories together. If absent, use the repository clone/copy instructions in the RADIUS base exercise. Check actual client IP, shared secret, LDAP base/bind and synthetic users. Run `sudo docker compose config` then `sudo docker compose up -d` in that folder; check `sudo docker compose ps` and logs. Preserve OPNsense local admin and do not replace its sole working login backend.

### Ready check and reset

Configure an OPNsense diagnostic RADIUS test against the server and prove one Access-Accept and one Access-Reject before lifecycle/authorization tasks. Install reviewed ldap-utils/freeradius-utils packages manually only if those CLI tools are needed. GUI roles must be configured separately; authentication does not install switch802.1X or accounting. Restore test identities/rules after use.

[Exercise library](../../../README.md)

## Purpose and preparation

Complete [RADIUS and LDAP](../IAM-001.03/README.md). Use AppSrv01's existing stack and
OPNsense diagnostic authentication. Preserve the local OPNsense administrator
session and the working fallback account. Record current LDAP base DN, user
search/filter, RADIUS client source and configured authentication server.

The repository's LDIF files seed initial directory creation. Editing them does
not guarantee a change in an existing LDAP volume. Back up the directory and
use reviewed `ldapadd`/`ldapmodify` operations for the running directory, or use
an isolated disposable copy. Do not delete the shared LDAP volume to add a user.
Install LDAP client utilities manually if absent and keep bind secrets out of
command arguments, screenshots and Git; prefer an interactive password prompt.

## Tasks

1. Create a uniquely named exercise user with the directory's required schema,
   attributes and password representation. Inspect the existing LDIF as a schema
   example, not a file to blindly replay. Record the new user's DN.
2. Verify a direct user bind, then RADIUS authentication and finally OPNsense's
   authentication diagnostic. Distinguish the service bind from the user's bind.
3. Test the correct password, wrong password and unknown user. Record each
   outcome and the corresponding LDAP/RADIUS log entry.
4. Disable the exercise identity using a mechanism actually enforced by this
   directory and RADIUS search/bind configuration. Record the change and prove
   a fresh authentication now fails. An unused `disabled` attribute is not a
   working control. If account locking is unavailable, document a reviewed
   temporary deny policy and its narrower scope.
5. Check an existing application session separately. Explain why preventing a
   new authentication does not necessarily terminate an already issued session.
6. Re-enable the test identity and prove a new successful authentication.

## Evidence and cleanup

Submit the identity lifecycle, sanitized changes and a three-stage diagnostic
matrix. Explain failure location and session behavior. Remove only your exercise
identity/policy, restore any changed filters, verify the original test user and
leave the local management fallback working. Continue with
[authorization](../IAM-003.04/README.md).

Source inspiration: [IU AAA](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-3/dag-1-session-4/aaa.md).
