# Dynamic Exercises portal

The **Exercises** tab is available in every GuacVM profile, including normal
OVS and Mini without SONiC or Wireshark. It reads the public
`EUD-cyber/eud-cyber` repository's `main` branch through the existing portal API.
No GitHub token, browser CDN, extra VM or exercise container is needed.

## Content and authoring

Git is the only content source. Add an English exercise at
`EXERCISES/PATH/<primary-area>/<exercise-code>/README.md`, for example
`EXERCISES/PATH/NETSEC/NETSEC-010.02/README.md`. Each of the nine area folders
has `index.md` for current tasks and `plan.md` for planned work. These are
navigation documents, not extra exercises; only exercise READMEs and the shared
`EXERCISES/README.md` catalogue enter portal page discovery. Shared tasks link
to their single primary-area folder. Old-to-current paths are recorded in
`EXERCISES/path-migrations.json`; exercise codes and Notion page IDs are stable.
Use ASCII letters, numbers, underscores, hyphens and dots in path components;
no spaces, traversal components or symlinks. `EXERCISES/README.md` is the index.
Other Markdown files are not separate portal pages: make a subfolder/README for
an independently selectable page. Files outside EXERCISES open on GitHub.

Runtime discovers README files independently of metadata. Publishing a new or
changed exercise now requires metadata and a Danish Notion counterpart; see
`EXERCISES/AGENTS.md`. Legacy unannotated pages still render. Minimal old metadata
remains accepted at runtime, but does not satisfy the publication checks:

```json
{
  "version": 1,
  "pages": {
    "EXERCISES/MY-TOPIC/README.md": {
      "title": "My exercise",
      "category": "Networks",
      "summary": "A short description",
      "difficulty": "",
      "objectives": [],
      "curriculum": [
        {"stage": "H3", "subject": "Network Security 1"},
        {"stage": "H5", "subject": "Network Security 3"}
      ]
    }
  }
}
```

Missing metadata uses a title derived from the folder and category Exercises.
Search covers title, summary, category, path, course/subject tags, difficulty and
resolved Danish curriculum goals. See the [curriculum and publication guide](exercise-course-tags.md)
for the sourced H3/H4/H5 goal catalogue, pair-scoped references, partial-coverage
notes and required/recommended/next exercise links. Extra exercises explicitly
claim no Hx/subject/goals, but still require progression and a Danish version.
Difficulty remains subject to instructor review. The overview is unassigned.
The overview uses one exercise-library table. Its sidebar page list and count
are hidden until a search or filter is active, avoiding a second full catalogue
beside the overview. Exercise pages retain the sidebar navigation.
Deleted/renamed pages disappear at the next successful refresh; update related
links and metadata in the same commit.

Write prerequisites, setup/download commands, bounded tasks, evidence/questions
and cleanup. Keep Docker operations in the relevant DOCKERFILES README and link
to it. Use relative links between exercises, for example
`../OT-COOLING/README.md#tasks`; they stay inside the portal and support browser
back/forward/bookmarks. Repository links outside the library and external links
open a separate tab. Code blocks are displayed, never executed by the portal.
Tables/lists/headings use GFM Markdown. Mermaid is shown as code, not executed.
HTML is sanitized, scripts/forms/iframes are removed, and external image embeds
are disabled. Relative repository images can be rendered from the pinned commit.

## Sync and offline behavior

An open tab checks the local API once a minute and when it becomes visible. The
API checks Git every five minutes; normal visible-tab updates appear within
about six minutes. **Refresh from Git** requests an earlier check, with a shared
two-minute minimum between manual checks. This protects the unauthenticated
GitHub API allowance. A first fetch uses three Git API calls; an unchanged
revision needs one reference check. Content files use raw.githubusercontent.com.
The server needs outbound HTTPS/DNS access to api.github.com and
raw.githubusercontent.com. Browsers only need access to GuacVM.

Discovery, metadata, index and each page are pinned to a Git commit, so one
refresh cannot mix files from different revisions. Content changes do not
require a VM reinstall, portal restart or frontend rebuild.

`/opt/guacamole/data/exercises-cache.json` persists across container/VM restarts
through the existing `/data` mount. A shared file lock prevents all API workers
from independently polling Git. The index is cached during discovery; other
pages are cached when opened. During an upstream outage, the last catalogue and
previously opened pages remain readable, with a **Cached copy** warning. A page
that was never cached has a clear retry error. A failed new-page download may
show an older cached revision; its source link points to that older revision.
Retries after upstream failure are limited to once a minute.

Limits: 100 README pages, 512 KiB per upstream response/page and an 8 MiB cached
JSON file. Older lazy page entries may be evicted to stay within the cache limit.
Large captures and binaries belong in TESTFILES or another linked folder, not
inside the exercise library. If GitHub rate-limits the lab, the cached copy is
used until checks succeed again; no GitHub credentials are exposed to clients.

## Installation and verification

Fresh Single/Big/Mini GuacVM installation downloads the Exercises backend,
frontend and pinned Markdown/sanitizer libraries with licenses from one reviewed
Git commit, verifying file hashes before service startup. The small cloud-init
snippet contains a downloader and file plan; see [asset delivery](../GUACVM/ASSET-DELIVERY.md). There are no
changes to switch installation, NAT rules or capture selection. Existing GuacVMs
need a code update or reinstall once to receive the new tab; later exercise
content updates are automatic.

Tests cover added/nested/deleted pages, content revision changes, shared cache,
restart/offline operation, failed refreshes, read-only path validation, actual
browser navigation/search, sanitized malicious Markdown, stale responses and
mobile layout. Manual acceptance: open Exercises, open a page, merge a new
README/content edit, refresh/wait, and confirm the page updates without any
GuacVM reinstall. Then briefly block Git egress and check cached/uncached pages.

The visual OT/Wazuh exercise has its own guide. Wazuh rules and alarms are
created by students, not installed by this portal. English Git and Danish Notion
versions must be updated together; GuacVM does not automatically publish Notion.
