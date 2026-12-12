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
    return pages


if __name__=='__main__':
    try: print('Validated curriculum, Danish counterparts and progression for',len(validate())-1,'exercises.')
    except (ValueError,KeyError,OSError) as error: sys.exit(str(error))
