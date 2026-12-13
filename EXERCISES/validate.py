"""Validate every authored exercise before publication (standard library only)."""
import json
import re
from pathlib import Path
import sys
import posixpath
from urllib.parse import unquote

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'INSTALLFILES/GUACVM/topology-api'))
from exercise_metadata import annotate, HOME, source_url


def validate_learning_paths(metadata, overview):
    """Every exercise needs path membership or an explicit standalone rationale."""
    marker = '\n## Learning paths\n'
    if marker not in overview:
        raise ValueError('Missing Learning paths section in exercise overview')
    section = overview.split(marker, 1)[1].split('\n## ', 1)[0]
    exercises = set(metadata['pages']) - {HOME}
    covered = set()
    for raw in re.findall(r'\[[^\]]+\]\(([^\s)]+)\)', section):
        if raw.startswith(('https://', 'http://', '#')):
            continue
        target = raw.split('#', 1)[0]
        if not target.endswith('/README.md'):
            continue  # Maintainer guides are not exercise-membership links.
        path = 'EXERCISES/' + target
        if path not in exercises:
            raise ValueError('Unknown learning-path exercise link: ' + raw)
        covered.add(path)
    for path in sorted(exercises):
        item = metadata['pages'][path]
        reason = item.get('learning_path_exclusion_reason')
        if reason is not None:
            if not isinstance(reason, str) or not 20 <= len(reason.strip()) <= 500:
                raise ValueError('Invalid learning-path exclusion reason: ' + path)
            if path in covered:
                raise ValueError('Exercise is both listed in a learning path and excluded: ' + path)
        if path not in covered and reason is None:
            raise ValueError('Missing learning-path membership or exclusion reason: ' + path)


def validate(root=ROOT):
    metadata=json.loads((root/'EXERCISES/metadata.json').read_text(encoding='utf-8'))
    pages=[dict(path=p.relative_to(root).as_posix()) for p in (root/'EXERCISES').rglob('README.md')]
    annotate(pages,metadata,strict=True)
    codes=set()
    levels={'01':'Easy','02':'Easy / medium','03':'Medium','04':'Medium / hard','05':'Hard'}
    for path,item in metadata['pages'].items():
        if path==HOME:continue
        if not isinstance(item.get('title_da'),str) or not item['title_da'].strip():
            raise ValueError('Missing Danish title: '+path)
        source_url(item.get('notion_url'))
        preparation=item.get('preparation')
        if not isinstance(preparation,dict) or any(not isinstance(preparation.get(lang),str) or len(preparation[lang].strip())<150 for lang in ('en','da')):
            raise ValueError('Missing concrete English/Danish CyberLab preparation: '+path)
        content=(root/path).read_text(encoding='utf-8')
        if '## CyberLab preparation\n\n'+preparation['en'] not in content:
            raise ValueError('README preparation and publication metadata differ: '+path)
        requirements=item.get('lab_requirements')
        if not isinstance(requirements,dict) or any(
            not isinstance(requirements.get(lang),list) or not 1<=len(requirements[lang])<=6 or
            any(not isinstance(line,str) or not 5<=len(line.strip())<=500 or '\n' in line for line in requirements[lang])
            for lang in ('en','da')
        ):
            raise ValueError('Missing short English/Danish lab requirements: '+path)
        block='## Lab requirements\n\n'+'\n'.join('- '+line for line in requirements['en'])+'\n\n'
        if content.count('## Lab requirements\n')!=1 or block not in content:
            raise ValueError('README lab requirements and publication metadata differ: '+path)
        if content.index('## Lab requirements\n')>content.index('## CyberLab preparation\n'):
            raise ValueError('Place lab requirements before detailed preparation: '+path)
        code=item.get('exercise_code')
        if not isinstance(code,str) or not re.fullmatch(r'(APPSEC|NETSEC|OFFSEC|DEFSEC|LOG|IAM|DATA|GRC|OT)-[0-9]{3}\.0[1-5]',code) or code.split('-')[1].startswith('000.'):
            raise ValueError('Missing or invalid exercise code: '+path)
        if code in codes:raise ValueError('Duplicate exercise code: '+code)
        codes.add(code)
        canonical=f"EXERCISES/PATH/{code.split('-')[0]}/{code}/README.md"
        if path!=canonical:raise ValueError('Exercise must use its canonical primary-path folder: '+path)
        if item.get('difficulty')!=levels[code.rsplit('.',1)[1]]:
            raise ValueError('Exercise code and difficulty differ: '+path)
        if '**Exercise code:** '+code not in content or not item.get('summary','').startswith(code+' · '):
            raise ValueError('Exercise code must be visible and searchable: '+path)
    validate_learning_paths(metadata, (root/HOME).read_text(encoding='utf-8'))
    overview=(root/HOME).read_text(encoding='utf-8')
    if (root/'EXERCISES/PATH/index.md').exists():
        for area in {code.split('-')[0] for code in codes}:
            folder=root/'EXERCISES/PATH'/area
            index=(folder/'index.md').read_text(encoding='utf-8')
            title=index.splitlines()[0].removeprefix('# ')
            row=next((line for line in overview.splitlines() if line.startswith('| '+title+' |') and len(line.split('|'))==6),None)
            if not row or not (folder/'plan.md').is_file():raise ValueError('Missing path progression or plan: '+area)
            expected={'EXERCISES/'+p for p in re.findall(r'\]\(([^)]+/README.md)\)',row)}
            actual={posixpath.normpath('EXERCISES/PATH/'+area+'/'+p) for p in re.findall(r'\]\(([^)]+/README.md)\)',index)}-{HOME}
            if actual!=expected:raise ValueError('Path index and shared progression differ: '+area)
    for path in (root/'EXERCISES').rglob('*.md'):
        for raw in re.findall(r'\]\(([^\s)]+)\)',path.read_text(encoding='utf-8')):
            if re.match(r'[A-Za-z]+:|#|//',raw):continue
            target=unquote(raw.split('#',1)[0])
            if not (path.parent/target).exists():raise ValueError('Broken Markdown link: '+str(path.relative_to(root))+': '+raw)
    migrations=root/'EXERCISES/path-migrations.json'
    if migrations.exists():
        old=json.loads(migrations.read_text(encoding='utf-8'))['paths']
        if len(set(old.values()))!=len(old) or set(old.values())!=set(metadata['pages'])-{HOME}:
            raise ValueError('Path migration map must identify every canonical exercise exactly once')
    return pages


if __name__=='__main__':
    try: print('Validated curriculum, Danish counterparts and progression for',len(validate())-1,'exercises.')
    except (ValueError,KeyError,OSError) as error: sys.exit(str(error))
