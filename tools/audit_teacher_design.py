"""Discover Teacher pages, their dependencies, and file-upload surfaces."""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def dependencies_of(seeds):
    """Inventory local code dependencies, including shared dynamic loaders.

    The graph is a candidate inventory, not proof every shared asset executes.
    """
    pending=list(seeds)
    seen=set()
    while pending:
        path=pending.pop()
        if path in seen or not path.is_file() or not path.is_relative_to(ROOT):
            continue
        if path.suffix not in ('.html','.js','.css'):
            continue
        seen.add(path)
        text=path.read_text(encoding='utf-8')
        refs=re.findall(r'''["']([^"'\s]+\.(?:js|css)(?:\?[^"'\s]*)?)["']''',text)
        for ref in refs:
            parsed=urlsplit(ref)
            if parsed.scheme or not parsed.path:
                continue
            if parsed.path.startswith('/assets/') or parsed.path.startswith('assets/'):
                target=ROOT/parsed.path.lstrip('/')
            else:
                target=path.parent/parsed.path
            target=target.resolve()
            if target not in seen:
                pending.append(target)
    return sorted(p.relative_to(ROOT).as_posix() for p in seen)


def discover():
    pages = sorted((ROOT / 'pages/teacher').rglob('*.html'))
    shared = set()
    dependencies = set()
    records = []
    for page in pages:
        text = page.read_text(encoding='utf-8')
        for link in re.findall(r'''(?:src|href)=["']([^"']+)["']''', text):
            parsed = urlsplit(link)
            if parsed.scheme or not parsed.path:
                continue
            target = (page.parent / parsed.path).resolve()
            if target.is_file() and target.is_relative_to(ROOT):
                dependencies.add(target.relative_to(ROOT).as_posix())
                if target.parent == ROOT / 'pages/shared' and target.suffix == '.html':
                    shared.add(target.relative_to(ROOT).as_posix())
        records.append({'page':page.relative_to(ROOT).as_posix(),
                        'redirect':bool(re.search(r'<meta[^>]+http-equiv=["\']refresh', text, re.I)),
                        'tables':len(re.findall(r'<table\b', text)),
                        'forms':len(re.findall(r'<form\b', text)),
                        'workspace':bool(re.search(r'class="[^"]*\btp-workspace\b', text)),
                        'inline_style_blocks':len(re.findall(r'<style\b', text))})
        classes=re.findall(r'class="([^"]+)"',text)
        boundaries=[value for value in classes if 'tp-workspace' in value.split()]
        records[-1].update(content_boundaries=boundaries,
            competing_boundary_dimensions=[value for value in boundaries if re.search(r'max-w-\[|\b(?:lg:|sm:)?(?:p|px|py|pb)-\d',value)],
            h1_count=len(re.findall(r'<h1\b',text)),
            search_fields=len(re.findall(r'type="search"|placeholder="[^"]*[Ss]earch',text)))
    uploads = []
    for base in (ROOT / 'pages', ROOT / 'assets/js'):
        for path in sorted(base.rglob('*')):
            if path.suffix not in ('.html', '.js') or path.name == 'upload-feedback.js':
                continue
            text = path.read_text(encoding='utf-8')
            patterns = {'file_input':r'type\s*=\s*["\']file["\']',
                        'multipart':r'new FormData\(', 'local_file_read':r'readAsDataURL\(',
                        'encoded_avatar':r'avatarBase64:'}
            kinds = {key:len(re.findall(pattern, text)) for key,pattern in patterns.items()}
            if any(kinds.values()):
                uploads.append({'file':path.relative_to(ROOT).as_posix(), **kinds})
    catalog = json.loads((ROOT / 'all_pages_data.json').read_text(encoding='utf-8'))
    registry_shared = sorted({entry['path'] for entry in catalog
        if entry.get('path','').startswith('pages/shared/') and 'teacher' in entry.get('roles',[])
        and (ROOT / entry['path']).is_file()})
    return {'teacher_pages':records, 'teacher_page_count':len(records),
            'shared_targets':sorted(shared), 'dependencies':sorted(dependencies),
            'shared_registry_candidates':registry_shared,
            'code_dependencies':dependencies_of(pages+[ROOT/path for path in dependencies]+[ROOT/path for path in registry_shared]),
            'upload_surfaces':uploads,
            'note':'Source discovery includes local previews and legacy placeholders; it does not certify a working backend upload.'}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=ROOT / 'scratch/teacher-design-inventory.json')
    args = parser.parse_args()
    data = discover()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2), encoding='utf-8')
    print(f"Discovered {data['teacher_page_count']} Teacher pages, {len(data['shared_targets'])} linked shared targets, {len(data['upload_surfaces'])} upload-related source files.")
