"""Build a portable Python zip application using an explicit source allowlist."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from hashlib import sha256

root = Path(__file__).resolve().parent
target = root/'DeadlineBro.pyz'
with ZipFile(target,'w') as archive:
    for source in ('challenge.py','bot.py','everyday.py','workflow.py','runtime.py','model.py','campus.py',
                   'hybrid.py','ml/__init__.py','ml/annotate.py','ml/crf.py','ml/weights.json'):
        name = '__main__.py' if source=='challenge.py' else source
        archive.writestr(ZipInfo(name), (root/source).read_bytes().replace(b'\r\n',b'\n'), ZIP_DEFLATED)
print('DeadlineBro.pyz SHA256',sha256(target.read_bytes()).hexdigest())
