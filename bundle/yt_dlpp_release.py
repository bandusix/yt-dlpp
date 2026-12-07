"""Build a native yt-dlpp release asset from the current checkout."""

import argparse
import datetime as dt
import os
import platform
import re
import runpy
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path


REPOSITORY = 'bandusix/yt-dlpp'
UPDATE_HINT = f'Download the latest yt-dlpp release from https://github.com/{REPOSITORY}/releases'
ROOT = Path(__file__).resolve().parent.parent
ASSETS = {
    ('linux', 'x86_64'): 'yt-dlpp_linux_x86_64',
    ('linux', 'arm64'): 'yt-dlpp_linux_arm64',
    ('darwin', 'arm64'): 'yt-dlpp_macos_arm64',
    ('darwin', 'x86_64'): 'yt-dlpp_macos_x86_64',
    ('win32', 'x86_64'): 'yt-dlpp_windows_x86_64.exe',
}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', required=True, help='Release version in YYYY.MM.DD.HHMM format')
    parser.add_argument('--asset', required=True, choices=ASSETS.values(), help='Published asset basename')
    args = parser.parse_args()

    try:
        if not re.fullmatch(r'[0-9]{4}\.[0-9]{2}\.[0-9]{2}\.[0-9]{4}', args.version):
            raise ValueError
        dt.datetime.strptime(args.version, '%Y.%m.%d.%H%M')
    except ValueError:
        parser.error('--version must be a valid timestamp in YYYY.MM.DD.HHMM format')

    machine = platform.machine().lower()
    architecture = {'amd64': 'x86_64', 'aarch64': 'arm64'}.get(machine, machine)
    native_asset = ASSETS.get((sys.platform, architecture))
    if not native_asset or struct.calcsize('P') != 8:
        parser.error(f'Unsupported build environment: {sys.platform} {machine} with {struct.calcsize("P") * 8}-bit Python')
    if args.asset != native_asset:
        parser.error(f'{sys.platform} {architecture} requires --asset {native_asset}')
    return args, architecture


def prepare_source(workspace, version):
    shutil.copytree(ROOT / 'yt_dlp', workspace / 'yt_dlp',
                    ignore=shutil.ignore_patterns('__pycache__', 'lazy_extractors.py'))
    shutil.copytree(ROOT / 'devscripts', workspace / 'devscripts',
                    ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copyfile(ROOT / 'THIRD_PARTY_LICENSES.txt', workspace / 'THIRD_PARTY_LICENSES.txt')

    python = [sys.executable, '-B']
    version_file = workspace / 'yt_dlp/version.py'
    subprocess.run([
        *python, 'devscripts/update-version.py', '-c', REPOSITORY, '-r', REPOSITORY,
        '-o', str(version_file), version,
    ], cwd=ROOT, check=True)
    metadata = runpy.run_path(str(version_file))
    if not re.fullmatch(r'[0-9a-f]{40}', metadata['RELEASE_GIT_HEAD'] or ''):
        raise SystemExit('Could not stamp the source commit for this release')

    subprocess.run([
        *python, 'devscripts/set-variant.py', 'other', '-M', UPDATE_HINT,
    ], cwd=workspace, check=True)
    subprocess.run([*python, 'devscripts/make_lazy_extractors.py'], cwd=workspace, check=True)


def windows_resources(workspace, version, asset):
    version_parts = tuple(map(int, version.split('.')))
    strings = {
        'CompanyName': 'bandusix',
        'FileDescription': 'yt-dlpp command-line media downloader',
        'FileVersion': version,
        'InternalName': 'yt-dlpp',
        'OriginalFilename': asset,
        'ProductName': 'yt-dlpp',
        'ProductVersion': version,
    }
    string_table = ',\n'.join(f'    StringStruct({name!r}, {value!r})' for name, value in strings.items())
    version_file = workspace / 'windows-version.txt'
    version_file.write_text(f'''
VSVersionInfo(
    ffi=FixedFileInfo(
        filevers={version_parts}, prodvers={version_parts},
        mask=0x3f, flags=0, OS=0x4, fileType=0x1, subtype=0, date=(0, 0),
    ),
    kids=[
        StringFileInfo([StringTable('040904B0', [
{string_table}
        ])]),
        VarFileInfo([VarStruct('Translation', [0x0409, 0x04B0])]),
    ],
)
''', encoding='utf-8')
    return version_file


def smoke_test(binary, workspace, version):
    expected = subprocess.check_output([
        sys.executable, '-B', '-c', (
            'from yt_dlp.extractor.fork_adapters import FORK_EXTRACTORS\n'
            'for extractor in FORK_EXTRACTORS: print(extractor.IE_NAME)'),
    ], cwd=workspace, encoding='utf-8')
    adapter_names = set(expected.splitlines())
    if not adapter_names:
        raise SystemExit('No bundled extractors found in the source tree')

    # Run outside the staged source and disable user config and plugins.
    environment = os.environ.copy()
    environment.pop('PYTHONPATH', None)
    environment.pop('YTDLP_NO_LAZY_EXTRACTORS', None)
    environment.update(YTDLP_NO_PLUGINS='1', PYTHONUTF8='1')
    command = [str(binary), '--ignore-config', '--no-plugin-dirs']
    options = {'cwd': binary.parent, 'env': environment, 'timeout': 90}
    actual_version = subprocess.check_output([*command, '--version'], **options).strip()
    if actual_version != version.encode('ascii'):
        raise SystemExit(f'Built binary reports version {actual_version!r}, expected {version!r}')

    for mode in ('lazy', 'eager'):
        if mode == 'eager':
            environment['YTDLP_NO_LAZY_EXTRACTORS'] = '1'
        extractors = subprocess.check_output([*command, '--list-extractors'], **options)
        # Windows frozen binaries may use a legacy code page for redirected output.
        names = {line.removesuffix(b' (CURRENTLY BROKEN)') for line in extractors.splitlines()}
        missing = sorted(name for name in adapter_names if name.encode('ascii') not in names)
        if missing:
            raise SystemExit(f'Built binary is missing {mode} extractors: {", ".join(missing)}')
    print(f'Validated yt-dlpp {version} and {len(adapter_names)} bundled extractors')


def main():
    args, architecture = parse_args()
    destination = ROOT / 'dist'
    destination.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination, prefix='.release-') as directory:
        workspace = Path(directory)
        prepare_source(workspace, args.version)
        build_options = [
            '--noconfirm',
            '--onefile',
            '--name', Path(args.asset).stem,
            '--additional-hooks-dir', 'yt_dlp/__pyinstaller',
            '--add-data', 'THIRD_PARTY_LICENSES.txt:.',
            '--exclude-module', 'setuptools',
            '--exclude-module', 'packaging',
            '--exclude-module', 'pkg_resources',
            '--collect-submodules', 'yt_dlp.extractor.fork_adapters',
        ]
        if sys.platform == 'win32':
            build_options.extend([
                '--icon', str(ROOT / '.github/yt-dlpp-icon.ico'),
                '--upx-exclude', 'vcruntime140.dll',
                '--version-file', str(windows_resources(workspace, args.version, args.asset)),
            ])
        elif sys.platform == 'darwin':
            build_options.extend(['--target-architecture', architecture])

        subprocess.run([
            sys.executable, '-B', '-m', 'PyInstaller', *build_options, 'yt_dlp/__main__.py',
        ], cwd=workspace, check=True)
        binary = workspace / 'dist' / args.asset
        smoke_test(binary, workspace, args.version)
        published_asset = destination / args.asset
        binary.replace(published_asset)
    print(f'Built {published_asset}')


if __name__ == '__main__':
    main()
