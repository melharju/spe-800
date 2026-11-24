"""Full document build using Tectonic's TeX/BibTeX and project index generator."""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, sys
from spe_800IndexBuilder import build as build_indexes

parser=argparse.ArgumentParser()
parser.add_argument('--tectonic',default=shutil.which('tectonic'))
parser.add_argument('--cache-dir')
args=parser.parse_args()
root=Path(__file__).resolve().parent
if not args.tectonic:parser.error('Provide --tectonic, or put tectonic on PATH.')
env=os.environ.copy()
if args.cache_dir:
    cache=Path(args.cache_dir).resolve();cache.mkdir(parents=True,exist_ok=True)
    env['TECTONIC_CACHE_DIR']=str(cache)
    # Supply a writable Fontconfig cache without changing system configuration.
    if os.name=='nt' and not env.get('FONTCONFIG_FILE'):
        fc=cache/'spe_800Fontconfig';fc.mkdir(exist_ok=True)
        config=fc/'spe_800Fonts.conf'
        fontdir=(Path(env.get('WINDIR','C:/Windows'))/'Fonts').as_posix()
        config.write_text('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><dir>'+fontdir+'</dir><cachedir>'+fc.as_posix()+'</cachedir></fontconfig>',encoding='utf-8')
        env['FONTCONFIG_FILE']=str(config)
logs=root/'build-evidence';logs.mkdir(exist_ok=True)
steps=[]
def run(name,cmd):
    p=subprocess.run(cmd,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (logs/('spe_800'+name+'.txt')).write_bytes(p.stdout)
    steps.append({'step':name,'command':list(map(str,cmd)),'return_code':p.returncode})
    print(name,'exit',p.returncode,flush=True)
    if p.returncode:
        print(p.stdout.decode(errors='replace')[-5000:]);raise SystemExit(p.returncode)
texcmd=[args.tectonic,'-X','compile','--keep-intermediates','--keep-logs','spe_800Manual.tex']
run('InitialTeXAndBibTeX',[args.tectonic,'-X','compile','--keep-intermediates','--keep-logs','spe_800Manual.tex'])
def inputs():
    return {ext:hashlib.sha256((root/('spe_800Manual.'+ext)).read_bytes()).hexdigest() for ext in ['idx','glo','acn']}
for n in range(1,6):
    before=inputs();index_counts=build_indexes(root)
    run('FinalTeX'+str(n),texcmd)
    log=(root/'spe_800Manual.log').read_text(encoding='utf-8',errors='replace')
    if inputs()==before and 'Rerun to get cross-references right' not in log:break
else:raise RuntimeError('Index page references did not converge after five passes.')
result={'engine':'Tectonic 0.17.0','steps':steps,'index_counts':index_counts,'index_input_hashes':inputs(),'index_page_references_stable':True,'pdf_sha256':hashlib.sha256((root/'spe_800Manual.pdf').read_bytes()).hexdigest()}
(logs/'spe_800BuildResult.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('Full build complete; glossary, acronym list and index references stable.')
