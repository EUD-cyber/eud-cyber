# IAM-003.04 · Authentication versus authorization

**Exercise code:** IAM-003.04 · **Difficulty:** 04 — Medium / hard.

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

Use the [RADIUS lab](../IAM-001.03/README.md) and two disposable exercise identities.
Keep a working local OPNsense administrator and an active fallback session.
Back up configuration. Use the installed OPNsense version's group/privilege and
external authentication workflow; determine whether local user/group association
or supported RADIUS attributes supply authorization in this deployment.

Do not assume every RADIUS Access-Accept grants GUI access or administrator
rights. Equally, do not assume current OPNsense cannot consume authorization
attributes merely because an older course described a different version.

## Tasks

1. Define a permission matrix: authentication diagnostic, GUI login, viewing
   status, reading rules and changing a harmless exercise setting. Assign an
   intended read-only role and a separate narrowly scoped editor role.
2. Authenticate both users through the same configured backend. Record the
   Access-Accept result before testing application permissions.
3. Configure each role using supported groups/privileges. Document the source
   of the role association and relevant reply attributes or local mapping.
4. In separate clean browser sessions, test each matrix row. Attempt a direct
   protected URL as well as checking menu visibility; a hidden button is not a
   sufficient authorization test. Use a disposable change with a known rollback.
5. Remove one exercise permission and test a fresh session. Record whether an
   existing session needs renewal. Check that the other identity is unaffected.
6. Explain authentication, authorization and accounting using actual evidence.
   Do not infer accounting records from an authentication success message.

## Evidence and cleanup

Submit the intended/observed matrix, sanitized mapping, rejected operation and
successful permitted operation. Restore the setting, remove exercise privileges
and identities, and verify local administration still works. Keep test passwords
and shared secrets out of the report.

Source inspiration: [IU AAA](https://github.com/alexandrainst/IU-kursus/blob/main/Kursus-3/dag-1-session-4/aaa.md).
Reference: [OPNsense access control](https://docs.opnsense.org/manual/users.html).
