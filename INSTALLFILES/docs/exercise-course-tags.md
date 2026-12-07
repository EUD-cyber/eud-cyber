# Exercise course and subject tags

## Scope

Every exercise in `EXERCISES/metadata.json` has suggested main-course and subject
tags in English. These are broad topic/teaching-placement tags, requested for
filtering in GuacVM. They do not certify coverage or completion of individual
curriculum objectives. `objectives` remains empty; individual goal mapping and
difficulty assessment are deferred. The overview is an index, not an exercise,
and has no course assignment.

The source is the supplied [course and subject overview](https://cyber-otter-be5.notion.site/M-lpinde-m-l-429b5effe0a88031b826d333f29a18e1),
reviewed on 7 December 2026. Tags are editorial suggestions based on the tasks
currently written, not a formal assessment or a translation of the Danish goal
text. Exercises can be reused or extended at other stages by an instructor.

| Main course | Source | English subject names |
|---|---|---|
| H3 | [H3](https://cyber-otter-be5.notion.site/429b5effe0a8802c8be2c66c5dd518c0) | Information and Cybersecurity 3; Endpoint Security 1; Network Security 1; Application Security 1; Data Security 1 |
| H4 | [H4](https://cyber-otter-be5.notion.site/429b5effe0a880d7a052e6f71344a831) | Information and Cybersecurity 3; Endpoint Security 1; Network Security 1; Application Security 1; Data Security 1 |
| H5 | [H5](https://cyber-otter-be5.notion.site/429b5effe0a880dabedfd659cfae4767) | Information and Cybersecurity 5; Endpoint Security 3; Network Security 3; Application Security 3; Data Security 3; Detection and Response 2 |

H3 and H4 list the same subjects and numbering in the supplied source. The tags
preserve that; they do not invent level-2 subjects for H4. “Information and
Cybersecurity” and “Detection and Response” are English display translations.
H3/H4 basic exercises focus on setup, observation and controls. H5 assignments
emphasize investigation, detection, SBOM or IT/OT analysis; some pages support
both. This is placement guidance, not an exercise difficulty scale.

## Editing and filtering

Keep stage and subject together in each entry, for example:

```json
"curriculum": [
  {"stage": "H3", "subject": "Application Security 1"},
  {"stage": "H4", "subject": "Application Security 1"},
  {"stage": "H5", "subject": "Application Security 3"}
]
```

Multiple tags are allowed. The portal combines category, main course, subject and
text search. A main course and subject must match the same entry: an H3 tag must
not be combined with a subject attached only to H5. Subject choices follow the
selected main course. Clearing a filter includes all values again. Selected
filters remain during Git refreshes when their values still exist.

Metadata remains the only source for assignments and available filter options;
there is no separate subject list in frontend code. Adding a tagged exercise or
changing its assignments is picked up by the normal Git sync. Untagged future
pages remain discoverable under All main courses / All subjects. Their omission
from a specific course filter is not a content-download failure.

Existing GuacVMs need the updated Exercises API and frontend once to receive
these filters. Subsequent metadata changes need no reinstall. Older cached or
untagged catalogues remain usable; course filters populate after a successful
Git metadata refresh. No Danish objective text is copied into the tags.
