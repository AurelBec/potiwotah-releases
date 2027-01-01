"""Parcours sur un émulateur neuf. Seuls les écrans de Potiwotah sont publiés."""
import datetime as dt
from zoneinfo import ZoneInfo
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
    if clock() != expected:
        set_clock()
        time.sleep(2)
    print(name, clock(), flush=True)
    png = adb('exec-out', 'screencap', '-p')
    assert clock() == expected
    assert png.startswith(b'\x89PNG') and len(png) > 40000
    pathlib.Path(name + '.png').write_bytes(png)


apk, = pathlib.Path('.').glob('*.apk')
version = re.fullmatch(r'potiwotah-(\d+\.\d+\.\d+)\.apk', apk.name).group(1)
# Même scène et même lumière pour comparer les versions, quelle que soit la date du build.
moment = dt.datetime(2027, 9, 11, 16, 7, tzinfo=ZoneInfo('Europe/Paris'))
expected = moment.strftime('%Y-%m-%d_%H:%M')


def set_clock():
    try:
        adb('shell', 'cmd', 'alarm', 'set-time', str(int(moment.timestamp() * 1000)))
    except subprocess.CalledProcessError:
        pass
    if clock() != expected:
        # Certaines images AOSP n’exposent pas la commande du service AlarmManager.
        adb('shell', 'date', '-u', moment.astimezone(dt.timezone.utc).strftime('%m%d%H%M%Y.00'))
    assert clock() == expected, (clock(), expected)


def clock():
    return adb('shell', 'date', '+%Y-%m-%d_%H:%M').decode().strip()


adb('install', str(apk))
adb('root')
adb('wait-for-device')
adb('shell', 'settings', 'put', 'global', 'auto_time', '0')
adb('shell', 'settings', 'put', 'global', 'auto_time_zone', '0')
adb('shell', 'settings', 'put', 'system', 'time_12_24', '24')
adb('shell', 'cmd', 'alarm', 'set-timezone', 'Europe/Paris')
set_clock()
print('Horloge Android', clock(), flush=True)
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
