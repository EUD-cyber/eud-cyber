"""Bounded curriculum/progression metadata shared by the portal and author checks."""
import re

HOME = 'EXERCISES/README.md'
PROGRESSION_KEYS = ('required', 'recommended', 'next')


def text(value, limit=500):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError('Invalid exercise metadata text')
    return value


def texts(value, limit=20):
    if not isinstance(value, list) or len(value) > limit:
        raise ValueError('Invalid exercise metadata list')
    return [text(item) for item in value]


def source_url(value):
    value = text(value)
    if not re.fullmatch(r'https://(?:[A-Za-z0-9-]+\.)?notion\.(?:site|so)/[^\s<>"\x27]+', value):
        raise ValueError('Invalid curriculum source URL')
    return value


def annotate(pages, meta, strict=False):
    """Resolve goal numbers within each Hx/subject pair; never execute Git data.

    Runtime accepts old/unannotated pages for backwards-compatible discovery.
    CI requires complete metadata for every authored exercise.
    """
    if meta.get('version') != 1 or not isinstance(meta.get('pages'), dict):
        raise ValueError('Invalid exercise metadata')
    paths = {page['path'] for page in pages}
    catalog = meta.get('curriculum_catalog', {})
    if not isinstance(catalog, dict) or len(catalog) > 20:
        raise ValueError('Invalid curriculum catalogue')
    for stage, course in catalog.items():
        if not re.fullmatch(r'H[1-9][0-9]?', stage) or not isinstance(course, dict):
            raise ValueError('Invalid curriculum stage')
        source_url(course.get('source'))
        subjects = course.get('subjects')
        if not isinstance(subjects, dict) or not 1 <= len(subjects) <= 30:
            raise ValueError('Invalid curriculum subjects')
        for name, subject in subjects.items():
            text(name, 100)
            if not isinstance(subject, dict): raise ValueError('Invalid subject')
            text(subject.get('name_da'), 100)
            goals = subject.get('goals')
            if not isinstance(goals, dict) or not 1 <= len(goals) <= 50:
                raise ValueError('Invalid curriculum goals')
            for number, goal in goals.items():
                if not re.fullmatch(r'[1-9][0-9]?', number): raise ValueError('Invalid goal number')
                text(goal, 4000)
    ids = set()
    for page in pages:
        item = meta['pages'].get(page['path'], {})
        if not isinstance(item, dict): raise ValueError('Invalid exercise metadata')
        authored = page['path'] != HOME
        placement = item.get('placement', 'unassigned')
        if placement not in ('curriculum', 'extra', 'unassigned'):
            raise ValueError('Invalid exercise placement')
        page['placement'] = placement
        page['placement_reason'] = item.get('placement_reason', '')
        if page['placement_reason']: text(page['placement_reason'])
        for key in ('title', 'category', 'summary', 'difficulty'):
            if key in item:
                if not isinstance(item[key], str) or len(item[key]) > 500:
                    raise ValueError('Invalid exercise metadata text')
                page[key] = item[key]
        legacy_goals = item.get('objectives', [])
        if not isinstance(legacy_goals, list) or len(legacy_goals) > 30 or any(not isinstance(g, str) or len(g) > 200 for g in legacy_goals):
            raise ValueError('Invalid exercise objectives')
        page['objectives'] = legacy_goals
        tags = item.get('curriculum', [])
        if not isinstance(tags, list) or len(tags) > 30: raise ValueError('Invalid exercise curriculum tags')
        page['curriculum'] = []
        if placement == 'extra' and tags:
            raise ValueError('Extra exercises must not claim curriculum alignment')
        pairs = set()
        for tag in tags:
            if not isinstance(tag, dict): raise ValueError('Invalid curriculum tag')
            stage, subject = tag.get('stage'), tag.get('subject')
            if not isinstance(stage, str) or not re.fullmatch(r'H[1-9][0-9]?', stage):
                raise ValueError('Invalid curriculum stage')
            text(subject, 100)
            if (stage, subject) in pairs: raise ValueError('Duplicate curriculum pair')
            pairs.add((stage, subject))
            numbers = tag.get('goals', [])
            if not isinstance(numbers, list) or len(numbers) > 30 or any(type(n) is not int or not 1 <= n <= 99 for n in numbers) or len(set(numbers)) != len(numbers):
                raise ValueError('Invalid curriculum goal references')
            resolved = []
            if strict or numbers:
                try: course = catalog[stage]; entry = course['subjects'][subject]
                except KeyError: raise ValueError('Unknown Hx/subject pair') from None
                for number in numbers:
                    try: goal = entry['goals'][str(number)]
                    except KeyError: raise ValueError('Unknown curriculum goal') from None
                    resolved.append(dict(number=number, text=goal))
                if strict and not numbers: raise ValueError('Exercise needs curriculum goals')
                page['curriculum'].append(dict(stage=stage, subject=subject, subject_da=entry['name_da'],
                    source=course['source'], goals=resolved, coverage=text(tag.get('coverage'))))
            else:
                page['curriculum'].append(dict(stage=stage, subject=subject))
        plan = item.get('progression', {})
        if not isinstance(plan, dict): raise ValueError('Invalid exercise progression')
        progression = dict(knowledge=texts(plan.get('knowledge', [])))
        seen = set()
        for kind in PROGRESSION_KEYS:
            refs = texts(plan.get(kind, []))
            for ref in refs:
                if ref not in paths or ref in (page['path'], HOME) or ref in seen:
                    raise ValueError('Invalid or duplicate progression reference')
                seen.add(ref)
            progression[kind] = refs
        page['progression'] = progression
        ident = item.get('id', '')
        if ident:
            if not isinstance(ident, str) or not re.fullmatch('[a-z][a-z0-9-]{1,79}', ident) or ident in ids:
                raise ValueError('Invalid or duplicate exercise ID')
            ids.add(ident)
        page['id'] = ident
        if item.get('notion_url'):
            page['notion_url'] = source_url(item['notion_url'])
        if strict and authored:
            if placement == 'unassigned' or (placement == 'curriculum' and not tags) or (placement == 'extra' and not page['placement_reason']):
                raise ValueError('Choose justified curriculum alignment or explain extra exercise placement')
            if not ident or not progression['knowledge'] or not all(k in plan for k in PROGRESSION_KEYS):
                raise ValueError('Exercise needs ID, curriculum and complete progression metadata: ' + page['path'])
    # Required completion dependencies must be an acyclic graph.
    graph = {p['path']: p['progression']['required'] for p in pages}
    visited, active = set(), set()
    def visit(path):
        if path in active: raise ValueError('Circular required exercise progression')
        if path in visited: return
        active.add(path)
        for dependency in graph[path]: visit(dependency)
        active.remove(path); visited.add(path)
    for path in graph: visit(path)
    if strict and set(meta['pages']) != paths: raise ValueError('Metadata and README inventory differ')
    return pages
