"""Validate every authored exercise before publication (standard library only)."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'INSTALLFILES/GUACVM/topology-api'))
from exercise_metadata import annotate, HOME, source_url


def validate(root=ROOT):
    metadata=json.loads((root/'EXERCISES/metadata.json').read_text(encoding='utf-8'))
    pages=[dict(path=p.relative_to(root).as_posix()) for p in (root/'EXERCISES').rglob('README.md')]
    annotate(pages,metadata,strict=True)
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
    return pages


if __name__=='__main__':
    try: print('Validated curriculum, Danish counterparts and progression for',len(validate())-1,'exercises.')
    except (ValueError,KeyError,OSError) as error: sys.exit(str(error))
