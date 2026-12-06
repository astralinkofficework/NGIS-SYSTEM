"""Build the self-contained, offline upload-design review artifact."""
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'docs/ui-previews/upload-feedback.html'
OUTPUT=SOURCE.with_name('upload-feedback-standalone.html')


def build():
    source=SOURCE.read_text(encoding='utf-8')
    def read(relative):
        path=(SOURCE.parent/relative).resolve()
        if not path.is_relative_to(ROOT):
            raise ValueError('Preview dependency is outside the repository')
        return path.read_text(encoding='utf-8')
    source=re.sub(r'<link rel="stylesheet" href="([^"]+)">',lambda match:'<style>\n'+read(match[1])+'\n</style>',source)
    source=re.sub(r'<script src="([^"]+)" defer></script>',lambda match:'<script>\n'+read(match[1]).replace('</script','<\\/script')+'\n</script>',source)
    OUTPUT.write_text(source,encoding='utf-8')
    print('Built '+OUTPUT.name+' (no external asset dependencies).')
    return OUTPUT


if __name__=='__main__':build()
