# Exercise curriculum, progression and Danish publication

Every student exercise has an English Git README and a Danish counterpart in
the [Notion Opgaver database](https://www.notion.so/434b5effe0a881318c5ff0c2666965a8).
The overview is an index, not an exercise. The requirements in
`EXERCISES/AGENTS.md` apply to every future exercise and material update.

## Curriculum source and scope

The source is the user's [curriculum overview](https://cyber-otter-be5.notion.site/429b5effe0a88031b826d333f29a18e1),
rechecked on 12 December 2026. `metadata.json` contains `curriculum_catalog`:
each Hx has its own source URL, review date, subject names and numbered Danish
objective texts. Whitespace is normalized; objective wording is retained.
`source_name` retains source subject labels; `name_da` provides Danish display
translations where the source uses English subject names.

| Hx | Source | English display subjects |
|---|---|---|
| H3 | [H3](https://cyber-otter-be5.notion.site/429b5effe0a8802c8be2c66c5dd518c0) | Information and Cybersecurity 3; Endpoint Security 1; Network Security 1; Application Security 1; Data Security 1 |
| H4 | [H4](https://cyber-otter-be5.notion.site/429b5effe0a880d7a052e6f71344a831) | Information and Cybersecurity 3; Endpoint Security 1; Network Security 1; Application Security 1; Data Security 1 |
| H5 | [H5](https://cyber-otter-be5.notion.site/429b5effe0a880dabedfd659cfae4767) | Information and Cybersecurity 5; Endpoint Security 3; Network Security 3; Application Security 3; Data Security 3; Detection and Response 2 |

H3 and H4 list the same subjects/numbers in the supplied source. Do not invent
level-2 subjects for H4. Education-wide competence objectives remain separate;
subject goal references do not imply competence-objective mapping.

These are proposed **partial teaching alignments**, not certification of complete
objective achievement. A broad objective may also require policies, organizational
work or automated response absent from the practical exercise. `coverage`
describes the written tasks/evidence being trained and their scope.

## Required metadata

Every exercise needs a stable `id`, English `title`, Danish `title_da`,
`notion_url`, category, explicit `placement` and complete `progression`.
Do not change an ID when only its title changes.

- `placement: "curriculum"`: include every justified Hx/subject pair in
  `curriculum`. Each tag has `stage`, English `subject`, integer `goals`
  scoped to that exact pair, and an English `coverage` explanation.
- `placement: "extra"`: empty `curriculum` and an English `placement_reason`.
  Enrichment such as a future mobile experiment need not claim an unsupported
  Hx, subject or goal. Display it under **Extra exercises / Ekstra opgaver**.
- The legacy unscoped `objectives` array remains empty.
- All exercises, including extras, require a Danish Notion student page.

Example progression:

```json
"progression": {
  "knowledge": ["TCP flows, timestamps and packet-capture permissions."],
  "required": ["EXERCISES/PATH/NETSEC/NETSEC-001.01/README.md"],
  "recommended": ["EXERCISES/PATH/LOG/LOG-004.02/README.md"],
  "next": ["EXERCISES/PATH/LOG/LOG-011.04/README.md"]
}
```

`knowledge` states concepts the student must understand. `required` means actual
completion prerequisites; `recommended` is optional preparation. `next` suggests
continuation. Use exact existing README paths, including nested pages. Entry
exercises may have empty dependency lists, but must state required knowledge.
Required dependencies must be acyclic; self-links, missing targets and duplicate
references across groups are rejected. The portal does not track completion or
enforce enrollment/access.

## Learning-path maintenance

Each exercise also has one `exercise_code`, for example `APPSEC-002.03`.
The prefix is its primary learning area, 002 is the permanent per-area number
(001-999), and .03 is difficulty. Levels are 01 Easy, 02 Easy / medium,
03 Medium, 04 Medium / hard and 05 Hard. Keep one code across all path memberships
and language versions. The English heading/code line, metadata `summary` prefix
and Danish Notion title/`Opgavekode` property must agree. Numbering is independent
of Hx and official subject/goal placement. Do not silently renumber existing tasks.

Every exercise must publish short `lab_requirements.en` / `lab_requirements.da`
bullet arrays. Render them as **Lab requirements** before detailed CyberLab
preparation in Git and **Labkrav** on its Danish Notion page. List only the actual
required VMs/services, with optional variants clearly marked. Windows tasks must
say that a compatible Windows client/server VM needs to be installed in the lab
first; Windows is not part of the default installation. See `EXERCISES/AGENTS.md`.

Each exercise folder contains its own English README. The Exercise library is
the complete catalogue; Learning paths groups links to those same exercises by
area in a suggested foundation/applied/advanced sequence. A path is not a second
copy of an exercise, automatic completion tracking or proof of curriculum coverage.
Path stages do not assign H3/H4/H5; use the exercise's actual course/subject tags.

For every new or materially changed exercise, update the relevant path(s) in
`EXERCISES/README.md` and check `progression` required/recommended/next links.
An exercise can appear in more than one path. Hard prerequisites take precedence
over the suggested sequence and may come from another path. Keep Danish Notion
prerequisite/continuation links synchronized when those relationships change.

All current exercises are included. For a future deliberately standalone exercise,
record `learning_path_exclusion_reason` in its metadata: a concrete English reason
of 20-500 characters. This is independent of curriculum/extra placement. Do not
use it to defer routine authoring work, and do not list and exclude the same page.
Keep the nine agreed areas in `EXERCISES/README.md`; revise the areas when the
user requests it. Keep the matching Danish overview under the Notion curriculum
parent up to date with focus and links to the same exercises' Danish pages.
Keep tasks separately selectable, with explicit prerequisites and a range of
difficulty; path position alone does not determine task difficulty.
An exercise without a justified direct goal link is an extra exercise even when
it belongs to a path. Theory/wiki links are deferred until the user asks for them.
`EXERCISES/validate.py`
rejects missing membership, invalid exclusions and broken local path links.
See `EXERCISES/AGENTS.md` for the mandatory publication checklist.

The Danish Notion database also has a manual `Kontrolleret` select property:
`Nej` / `Ja`. New exercises start at `Nej`; the user chooses `Ja` after verifying
the task. Preserve existing choices during publication/synchronization and do
not infer human verification from CI or a published page. Report a need for
renewed review when an exercise changes materially.

## Portal and sync

Main course (Hx) and Subject filters match the same curriculum entry. Search
includes the resolved Danish objective text and number. Each exercise displays
knowledge, predecessor/successor links and an expandable objective list grouped
by Hx/subject with source references. English UI and exercises stay English;
official goal texts stay Danish. A link opens the Danish Notion counterpart.

New metadata edits use the existing Git refresh/cache behavior. Existing GuacVMs
need the updated API and frontend once; later content edits need no reinstall.
An old cache is re-annotated on a successful check even at the same Git SHA.
Invalid refreshed metadata preserves the previous catalogue in cached mode.
Runtime still discovers legacy unannotated pages; publication CI requires full
metadata for every authored README.

## Publish both languages

1. Write/update the complete English exercise and its metadata in Git.
2. Read the actual curriculum source. Choose justified goal numbers, explain
   partial coverage and define realistic prerequisites and next steps, or mark
   the exercise as extra with a reason.
3. Create/update the Danish Notion student page with purpose, preparation, tasks,
   evidence and cleanup. Keep commands, versions and technical identifiers intact.
   A Danish title or a Git link alone is insufficient.
4. Save the Notion URL and Danish title in metadata. In Notion, include the same
   stable ID, exact Hx/subject/goal combinations, source links and progression;
   link Danish predecessor/successor pages. Record the reviewed Git SHA.
5. Run `python EXERCISES/validate.py`, API tests and relevant browser tests.

Git is the technical source. Notion publication is a required author workflow,
not a background sync service; no Notion credential is installed in GuacVM/CI.
CI checks schema/references, not semantic translation accuracy or external page
accessibility. Authors must actually verify these. If write access is unavailable,
report the unpublished counterpart and do not call the exercise complete.
Publication, instructor assessment and actual lab acceptance are separate.
