"""Extract the film's type from the app's pinned Fontsource dependencies."""
from pathlib import Path
from fontTools.ttLib import TTFont
from story import R

out = R / 'fonts'
out.mkdir(parents=True, exist_ok=True)
root = Path(__file__).resolve().parents[2]
for family, weights in [('sans', (400, 600)), ('mono', (400, 500, 600))]:
    name = f'ibm-plex-{family}'
    for weight in weights:
        font = TTFont(root / 'node_modules' / '@fontsource' / name / 'files' / f'{name}-latin-{weight}-normal.woff2')
        font.flavor = None
        font.save(out / f'{family}-{weight}.ttf')
