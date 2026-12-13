# Mandatory exercise publication rules

These requirements apply to every new or materially changed exercise, including
nested README pages. Do not finish or merge an exercise with either language
version or its curriculum/progression metadata missing.

- Write the complete student exercise in **English** in Git. Publish a matching
  **Danish** student exercise in the Notion Opgaver database under “Opgaver,
  målpinde og kompetencemål for datatekniker med speciale i cybersikkerhed”.
  A Danish title or Git link alone is not the Danish exercise. Preserve commands,
  technical identifiers, prerequisites, evidence requirements and cleanup.
- Add/update the entry in `metadata.json`: stable `id`, English `title`, Danish
  `title_da`, `notion_url`, category, placement and complete progression.
- Give each exercise exactly one human-readable `exercise_code`, such as
  `APPSEC-002.03`: primary area, a three-digit permanent number (001-999), then
  a dot and difficulty 01-05. Prefixes: APPSEC (web/application), NETSEC
  (networks), OFFSEC (offensive), DEFSEC (hardening), LOG (analysis/detection/
  response), IAM (identity), DATA (data/recovery), GRC and OT. Choose the main
  practical element when several paths apply; do not generate one code per path
  or equate the prefix with official Hx/subject placement. Allocate the next
  unused number within the area, keep existing numbers, and never renumber or
  reuse retired numbers. Difficulty is 01 Easy, 02 Easy / medium, 03 Medium,
  04 Medium / hard, 05 Hard. Match the metadata `difficulty`, English heading/
  code line, and Danish Notion title, `Opgavekode` property and code/level line.
  Keep the code at the start of `summary` so deployed portal search finds it.
  Keep the descriptive internal `id`, exercise code and Notion page IDs stable.
  Store each canonical exercise at
  `EXERCISES/PATH/<primary-area>/<exercise-code>/README.md`, for example
  `EXERCISES/PATH/NETSEC/NETSEC-010.02/README.md`. The nine primary-area
  folders are NETSEC, OFFSEC, APPSEC, DEFSEC, LOG, IAM, DATA, GRC and OT.
  Each area has `index.md` for current path membership/progression and `plan.md`
  for future work; `EXERCISES/PATH/index.md` is their shared index. Keep these
  indexes/plans out of README discovery so they do not become duplicate tasks.
  Link shared exercises across paths rather than copy or renumber them.
  For an authorised move, update relative links, Git URLs, metadata/progression,
  tests/workflow paths, all path indexes and Notion Git references together.
  Preserve old-reference traceability in `EXERCISES/path-migrations.json`.
  A Git folder migration does not call for redesigning Notion. Keep its existing
  path overview, database views, filters and canonical exercise pages; update
  Git properties/body links and source revisions. Change Notion navigation only
  when the user explicitly requests that separate change.
  Do not silently change a published code when reassessing difficulty; report
  the proposed change and retain old-reference traceability when it is approved.
- Choose `placement: "curriculum"` with justified Hx/subject/goal pairs, or
  `placement: "extra"` with an English `placement_reason` and empty `curriculum`.
  Do not force a subject or goal onto an enrichment exercise. Extra exercises
  still require a Danish Notion version and progression; publish them as
  **Ekstra opgaver** in Notion and **Extra exercises** in the English portal.
- Each curriculum entry pairs **one Hx with one subject** and the applicable
  source goal numbers. Include every justified pair, including multiple stages
  or subjects. Never infer goal numbers from a subject name or cross-match an
  Hx with another entry's subject. Use `curriculum_catalog` and its Notion sources.
  These alignment requirements apply only to curriculum exercises.
- Keep official objective wording in Danish. State in English which written
  tasks/evidence support the proposed partial alignment (`coverage`). An exercise
  does not certify full achievement of a broad curriculum objective. Do not add
  whole subjects/goals for optional work that is not actually described.
- Define required knowledge, exercises that must be completed first, recommended
  preparation and next exercises in `progression`. Use existing README paths;
  empty dependency lists are valid for entry exercises. Required dependencies
  must not be circular. Do not require unavailable optional hardware/software
  without saying so in the preparation instructions.
- Maintain **Learning paths** in `EXERCISES/README.md` whenever adding or
  materially changing an exercise. Place it in at least one relevant area and
  a sensible position in the suggested progression. Keep the agreed nine areas:
  Networks and network security; Offensive security; Web and application
  security; Defensive security and hardening; Log analysis, detection and
  incident response; Identity and access management; Data security and recovery;
  GRC, risk and security management; OT and IoT security. Change these areas
  only when the user requests it. Describe each path's actual focus and avoid
  implying that a path already covers all of its possible subject matter.
  Review the existing path as a whole, not only the new link, and preserve the
  single combined Exercise library and its practical Focus descriptions.
  Both curriculum and extra exercises can belong to a path; path membership
  does not assign Hx, subjects or goals. Never force curriculum alignment just
  to fit a path. If an exercise is intentionally standalone, record a concrete
  `learning_path_exclusion_reason` in its metadata (20-500 characters)
  instead of silently omitting it. Do not list and exclude the same exercise.
  Keep `progression` prerequisites and next steps consistent with the path;
  follow hard prerequisites even when they are in another area. Update Danish
  Notion prerequisite/next-step links when those relationships change.
  `validate.py` checks path coverage and broken links. Before merging, verify
  the overview and exercise links in the Guacamole browser test. The overview
  is shared with Git/Guacamole; paths link to the original exercise folders
  rather than duplicating their READMEs.
- Keep exercises small, separately selectable and available across a range of
  difficulty. Give a new independently assessed task its own folder/README and
  Danish Notion exercise rather than continually expanding a large guide.
  Make required knowledge, required prior exercises and optional recommendations
  explicit. A learning path can connect independent tasks; it is not a reason
  to merge them or to force a linear dependency. Do not equate path position
  with difficulty or Hx. Review difficulty against the actual task.
  Maintain the Danish learning-path overview under the Notion curriculum parent
  with the same nine areas, focus and exercise membership as Git, linking to
  the Danish exercise pages. Curriculum and extra tasks can share a path;
  without a justified direct goal link use extra placement. Do not introduce
  theory/wiki links yet; the user has deferred that work.
- Every old and new exercise must start its preparation with a short
  **Lab requirements** section in English and **Labkrav** in Danish. List the
  actual required lab VMs/services and additional manual installations in a
  few bullets. Distinguish required and optional components, and OVS **or**
  SONiC when either topology works; do not require a live sensor for offline
  analysis or an entire lab for a document-only case. Store matching bullet
  arrays in `lab_requirements.en` / `lab_requirements.da` in metadata. Put the
  English block before detailed CyberLab preparation and publish the Danish
  block on the Notion exercise page. The publication validator enforces this.
  **Windows is not installed by default:** every Windows-dependent exercise
  must explicitly require installing a suitable Windows client/server VM in
  the lab first (or reusing the VM installed for a prerequisite), with any
  needed Defender/ASR capabilities or Wazuh agent. Never imply that selecting
  the default lab automatically provides Windows.
- Every old and new exercise must include **CyberLab preparation** before its
  tasks, with actual required/optional VM selections, data-network/management
  boundaries, files/downloads, tools and manual service/container start steps,
  a readiness check, and reset/cleanup. Do not equate deployed VM with running
  service, enrolled agent or usable sensor. A missing Windows/MDM/scanner/Editor
  environment must be stated as a blocking prerequisite, not silently assumed.
  Put matching English/Danish preparation in `metadata.json` under
  `preparation.en` / `preparation.da`; the README must contain the English block
  verbatim and the Danish Notion page must contain the Danish block. The CI
  validator checks the Git side; verify Notion publication explicitly.
- In Notion, use Danish names and prose, source links, exact Hx/subject/goal
  combinations, prerequisites and links to preceding/following Danish exercises.
  Update both versions together and record the source Git revision. Do not call
  content lab-tested unless an actual run supports that status.
  New Danish exercise rows start with `Kontrolleret: "Nej"`. The user chooses
  `"Ja"` after personally verifying an exercise. Preserve this manual field
  during synchronization; never mark it Ja or clear an existing Ja automatically.
  Report when a changed exercise may need renewed review.
- Run `python EXERCISES/validate.py` and the Exercises API/browser tests for
  metadata or presentation changes. CI requires metadata for every README.
  Validate local Markdown links in the path indexes and plans as well, and
  keep Notion's Danish path navigation consistent with their membership.
- Keep English Git as the technical source; Notion is the Danish counterpart.
  Synchronization is a publication workflow, not an automatic Notion service.
  If Notion write access is unavailable, finish the local work but explicitly
  report the unpublished Danish version; do not claim the exercise is complete.

See `INSTALLFILES/docs/exercise-course-tags.md` and `exercises-portal.md` for
schema, source references and portal deployment behavior.
