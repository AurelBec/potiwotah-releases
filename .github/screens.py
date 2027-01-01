"""Parcours sur un émulateur neuf. Seuls les écrans de Potiwotah sont publiés."""
import pathlib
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
