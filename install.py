#!/usr/bin/env python3
"""Non-destructive user configuration; never provisions packages or system settings."""
import argparse
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent
DEFAULT = {
    "config/fish/provision.fish": ".config/fish/conf.d/provision.fish",
    "config/vim/vimrc": ".vimrc",
    "config/nvim/init.vim": ".config/nvim/init.vim",
    "config/tmux/tmux.conf": ".tmux.conf",
    "config/bash/provision.sh": ".config/provision/bash.sh",
}

def install(home: Path, apply: bool, i3: bool = False):
    home = home.resolve(strict=True)
    files = dict(DEFAULT)
    if i3:
        files["config/i3/config"] = ".config/i3/config"
    for source, relative in files.items():
        dest = home / relative
        # Never follow existing links or write outside the user's home.
        for parent in [dest, *dest.parents]:
            if parent == home:
                break
            if parent.is_symlink():
                print(f"SKIP linked path: {relative}")
                break
        else:
            raise RuntimeError("Invalid home")
        if any(x.is_symlink() for x in [dest, *dest.parents] if x != home and home in x.parents):
            continue
        content = (ROOT / source).read_bytes()
        if dest.exists():
            if dest.is_file() and dest.read_bytes() == content:
                print(f"UNCHANGED {relative}")
            else:
                print(f"SKIP existing {relative}")
            continue
        print(f"{'CREATE' if apply else 'PLAN'} {relative}")
        if apply:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as out:
                out.write(content)
    print("Existing configuration, Git identity and login shell were not replaced.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--plan", action="store_true")
    parser.add_argument("--i3", action="store_true")
    args = parser.parse_args()
    install(Path.home(), args.apply, args.i3)

if __name__ == "__main__":
    main()
