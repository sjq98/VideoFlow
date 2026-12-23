"""Install the two published Kokoro packs for VideoFlow. Python 3.12+."""
from hashlib import file_digest
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import os
import tarfile

BASE = 'https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/'
MODELS = Path(os.environ.get('VF_MODELS', Path(__file__).resolve().parent / 'models'))
PACKS = {
    'kokoro-en-v0_19': '912804855a04745fa77a30be545b3f9a5d15c4d66db00b88cbcd4921df605ac7',
    'kokoro-int8-multi-lang-v1_1': '259c9c8bc906d6078e4e0570421885dabb68b539c2f970fcbb890a58eeaf3e9c',
}


def validate(path):
    expected = ['tokens.txt', 'voices.bin', 'espeak-ng-data']
    if 'int8' in path.name:
        expected += ['model.int8.onnx', 'lexicon-us-en.txt', 'lexicon-zh.txt']
    else:
        expected += ['model.onnx']
    for filename in expected:
        if not (path / filename).exists():
            raise FileNotFoundError(f'Incomplete pack at {path}. Missing {filename}. '
                                    'Move the incomplete directory aside before retrying.')


def install(name, digest):
    target = MODELS / name
    if target.exists():
        validate(target)
        print('Already installed:', name)
        return
    print('Downloading:', name, flush=True)
    with TemporaryDirectory(dir=MODELS) as tmp:
        archive = Path(tmp) / (name + '.tar.bz2')
        with urlopen(BASE + archive.name, timeout=120) as response, archive.open('wb') as out:
            copyfileobj(response, out)
        with archive.open('rb') as src:
            if file_digest(src, 'sha256').hexdigest() != digest:
                raise ValueError(f'Digest mismatch for {name}')
        with tarfile.open(archive, 'r:bz2') as pack:
            pack.extractall(tmp, filter='data')
        staged = Path(tmp) / name
        validate(staged)
        staged.rename(target)
        print('Installed:', name)


if __name__ == '__main__':
    MODELS.mkdir(parents=True, exist_ok=True)
    for model, sha256 in PACKS.items():
        install(model, sha256)
