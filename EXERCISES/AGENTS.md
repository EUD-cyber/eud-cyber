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
  a sensible position in the suggested progression; add a new area if needed.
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
- Run `python EXERCISES/validate.py` and the Exercises API/browser tests for
  metadata or presentation changes. CI requires metadata for every README.
- Keep English Git as the technical source; Notion is the Danish counterpart.
  Synchronization is a publication workflow, not an automatic Notion service.
  If Notion write access is unavailable, finish the local work but explicitly
  report the unpublished Danish version; do not claim the exercise is complete.

See `INSTALLFILES/docs/exercise-course-tags.md` and `exercises-portal.md` for
schema, source references and portal deployment behavior.
