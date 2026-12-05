#!/usr/bin/env python3
"""Portable private skills-only archive. No account settings or session data."""
import argparse, hashlib, json, os, re, zipfile
from pathlib import Path, PurePosixPath
ROOTS=(".claude/skills",".codex/skills",".agents/skills",".gemini/skills")
DOCS={".md",".txt"}
# Copy documentation only; scripts/dependencies remain in original repositories.
EXCLUDED={"node_modules","vendor","dist","build","cache","logs","sessions","history",".system",".git","tests","test-results"}
def linked(p):
    try:return p.is_symlink() or bool(getattr(p.lstat(),"st_file_attributes",0)&0x400)
    except FileNotFoundError:return False
def valid(rel):
    p=PurePosixPath(rel)
    return not p.is_absolute() and ".." not in p.parts and "\\" not in rel and ":" not in rel and any(rel.startswith(root+"/") for root in ROOTS) and len(p.parts)>=4 and all(not x.startswith(".") and x.lower() not in EXCLUDED for x in p.parts[2:]) and p.suffix.lower() in DOCS
def export(home,bundle):
    home=home.resolve(strict=True);files={};skills=[]
    for root in ROOTS:
        base=home/root
        if not base.is_dir():continue
        for skill in sorted(base.iterdir()):
            if skill.name.startswith(".") or not skill.is_dir():continue
            resolved=skill.resolve()
            if linked(skill) and not any(resolved.is_relative_to((home/x).resolve()) for x in ROOTS):continue
            entry=resolved/"SKILL.md"
            if not entry.is_file() or linked(entry):continue
            rel=root+"/"+skill.name+"/SKILL.md"
            if entry.stat().st_size>2_000_000:continue
            files[rel]=entry.read_bytes();skills.append(root+"/"+skill.name)
            for directory in ("references","examples","resources"):
                sub=resolved/directory
                if not sub.is_dir() or linked(sub):continue
                for cur,dirs,names in os.walk(sub,followlinks=False):
                    c=Path(cur)
                    dirs[:]=[x for x in dirs if not x.startswith(".") and x.lower() not in EXCLUDED and not linked(c/x) and len(c.relative_to(sub).parts)<3]
                    for name in names:
                        f=c/name;rel=root+"/"+skill.name+"/"+f.relative_to(resolved).as_posix()
                        if valid(rel) and f.is_file() and not linked(f) and f.stat().st_size<=2_000_000:files[rel]=f.read_bytes()
    if not skills:raise RuntimeError("No user skill entries found")
    bundle.parent.mkdir(parents=True,exist_ok=True)
    manifest={"version":1,"skills":skills,"files":{k:hashlib.sha256(v).hexdigest() for k,v in files.items()}}
    with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json",json.dumps(manifest,ensure_ascii=False,indent=2))
        for k,v in sorted(files.items()):z.writestr(k,v)
    print(f"Exported {len(skills)} skills; {len(files)} documentation files; {bundle.stat().st_size} bytes")
def restore(home,bundle,apply):
    home=home.resolve(strict=True)
    with zipfile.ZipFile(bundle) as z:
        m=json.loads(z.read("manifest.json"));files=m["files"]
        if m["version"]!=1 or len(z.namelist())!=len(files)+1 or set(z.namelist())!=set(files)|{"manifest.json"}:raise ValueError("Invalid archive")
        for rel,digest in files.items():
            if not valid(rel) or z.getinfo(rel).file_size>2_000_000 or hashlib.sha256(z.read(rel)).hexdigest()!=digest:raise ValueError("Invalid member")
        new=same=skipped=0
        for rel in files:
            dest=home/rel
            if any(linked(x) for x in [dest,*dest.parents] if x!=home and home in x.parents):skipped+=1;continue
            data=z.read(rel)
            if dest.exists():
                if dest.is_file() and dest.read_bytes()==data:same+=1
                else:skipped+=1
                continue
            new+=1
            if apply:
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open("xb") as f:f.write(data)
        print(f"{'Created' if apply else 'Would create'} {new}; unchanged {same}; existing/linked skipped {skipped}")
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("action",choices=("export","restore"));p.add_argument("bundle",type=Path);p.add_argument("--home",type=Path,default=Path.home());p.add_argument("--apply",action="store_true");a=p.parse_args()
    if a.action=="export":export(a.home,a.bundle)
    else:restore(a.home,a.bundle,a.apply)
if __name__=="__main__":main()
