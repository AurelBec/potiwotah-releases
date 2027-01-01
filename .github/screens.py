"""Parcours sur un émulateur neuf. Seuls les écrans de Potiwotah sont publiés."""
import os
import pathlib
import shutil
import re
import subprocess
import time
import xml.etree.ElementTree as ET

package = 'io.github.aurelbec.potiwotah'


def adb(*args):
    return subprocess.check_output(['adb', *args], timeout=45)


def screen(label):
    for _ in range(4):
        time.sleep(2)
        adb('shell', 'uiautomator', 'dump', '/sdcard/screen.xml')
        root = ET.fromstring(adb('exec-out', 'cat', '/sdcard/screen.xml'))
        labels = []
        for node in root.iter('node'):
            if node.get('package') != package:
                continue
            text = node.get('text') or node.get('content-desc') or ''
            labels.append(text)
            if label in text:
                return node
    raise RuntimeError((label, labels))


def tap(label):
    node = screen(label)
    x, y, x2, y2 = map(int, re.findall(r'\d+', node.get('bounds')))
    adb('shell', 'input', 'tap', str((x+x2)//2), str((y+y2)//2))


def capture(name, label):
    screen(label)
    png = adb('exec-out', 'screencap', '-p')
    assert png.startswith(b'\x89PNG') and len(png) > 40000
    pathlib.Path(name + '.png').write_bytes(png)


apk, = pathlib.Path('.').glob('*.apk')
adb('install', str(apk))
adb('shell', 'am', 'start', '-W', '-n', package + '/.MainActivity')
tap('Gourde')
tap('Tasse')
tap('Petit verre')
capture('accueil', '850')
tap('Stats')
capture('calendrier', 'Stats')
tap('Réglages')
capture('reglages', 'Réglages')

# Les URL changent à chaque version pour éviter de conserver les anciennes captures en cache.
version = re.fullmatch(r'potiwotah-(\d+\.\d+\.\d+)\.apk', apk.name).group(1)
archive = pathlib.Path('captures') / ('v' + version)
archive.mkdir(parents=True, exist_ok=True)
for name in ('accueil.png', 'calendrier.png', 'reglages.png'):
    shutil.copyfile(name, archive / name)
if os.environ.get('ARCHIVE'):
    # Seul le dossier de la version historique sera commité.
    raise SystemExit(0)

for name in ('README.md', 'index.html'):
    path = pathlib.Path(name)
    text = re.sub(r'\.png\?v=[0-9.]+', '.png?v=' + version, path.read_text())
    text = re.sub(r'Captures Android · v[0-9.]+', 'Captures Android · v' + version, text)
    path.write_text(text)
