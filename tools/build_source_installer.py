"""Build a source installer ZIP from an explicit allowlist; exclude user data."""
from pathlib import Path
import argparse,html,zipfile,hashlib,json,tomllib
ROOT=Path(__file__).resolve().parents[1]

def render_docs():
    """Refresh browser manuals independently of installer packaging."""
    for stem in ('USER_MANUAL_TH','STICKER_PROMPTS_TH'):
        source=ROOT/'docs/user'/f'{stem}.md'
        body=[]
        for line in source.read_text(encoding='utf-8-sig').splitlines():
            if line.startswith('# '): body.append('<h1>'+html.escape(line[2:])+'</h1>')
            elif line.startswith('## '): body.append('<h2>'+html.escape(line[3:])+'</h2>')
            elif line.strip(): body.append('<p>'+html.escape(line)+'</p>')
        (source.with_suffix('.html')).write_text('<!doctype html><html lang="th"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>'+stem+'</title><style>body{font:18px/1.7 system-ui,sans-serif;max-width:960px;margin:36px auto;padding:0 24px;color:#222}h2{margin-top:2em}p{white-space:pre-wrap;overflow-wrap:anywhere}</style>'+''.join(body)+'</html>',encoding='utf-8')


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'output/releases',
                        help='Release destination; existing ZIP/checksum files are never overwritten.')
    args=parser.parse_args(argv)
    out=args.output_dir.expanduser().resolve()
    version=tomllib.loads((ROOT/'engine/pyproject.toml').read_text(encoding='utf-8'))['project']['version']
    target=out/f'MT-Line-Sticker-Studio-{version}-Windows-Setup.zip'
    checksum=target.with_suffix('.zip.sha256')
    for existing in (target,checksum):
        if existing.exists():
            raise FileExistsError(f'Release already exists: {existing}. Use a new --output-dir.')
    render_docs()
    paths=[]
    for folder in ('engine/src','engine/tests','docs/user','tools/launchers'):
        paths.extend(p for p in (ROOT/folder).rglob('*') if p.is_file() and not any(s in ('__pycache__','.pytest_cache') or s.endswith('.egg-info') for s in p.parts) and p.suffix not in ('.pyc','.log'))
    # Only shipped visual assets; never scan arbitrary user-data directories.
    assets=ROOT/'assets'/'icons'
    if assets.exists(): paths.extend(p for p in assets.rglob('*') if p.is_file() and p.suffix.lower() in ('.png','.svg','.ico','.icns'))
    paths.extend([ROOT/'engine/tools/studio_launcher.ps1',ROOT/'tools/build_source_installer.py'])
    for tool in ('benchmark_real_set.py','test_real_set.py','verify_real_outputs.py'):
        candidate=ROOT/'engine/tools'/tool
        if candidate.is_file(): paths.append(candidate)
    paths.extend([ROOT/'Install.bat',ROOT/'Start.bat',ROOT/'README-TH.txt'])
    paths.extend([ROOT/'engine/pyproject.toml',ROOT/'engine/README.md'])
    files={p.relative_to(ROOT).as_posix():p.read_bytes() for p in paths}
    files['input/README.txt']=b'Place your sticker sheet PNG files here, or select another input folder.\n'
    files['SHA256SUMS.json']=json.dumps({name:hashlib.sha256(data).hexdigest() for name,data in sorted(files.items())},indent=2).encode()
    out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(files.items()): z.writestr('MTLineSticker/'+name,data)
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        for name,digest in json.loads(z.read('MTLineSticker/SHA256SUMS.json')).items():
            assert hashlib.sha256(z.read('MTLineSticker/'+name)).hexdigest()==digest
    with checksum.open('x',encoding='ascii') as stream:
        stream.write(hashlib.sha256(target.read_bytes()).hexdigest()+'  '+target.name+'\n')
    print(target); print(f'{len(files)} files; {target.stat().st_size} bytes; checksums verified')
if __name__=='__main__': main()
