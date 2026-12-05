# Personal dotfiles

For Ubuntu 26.04 / 24.04 LTS and Windows 11. Install packages using https://github.com/librevlad/provision first. This repository only manages user configuration. No default PHP, Composer, PhpStorm, hard-coded username, sudoers, root-level changes, external roles, automatic cloning or plugin downloads.

Ubuntu:
    python3 install.py
    python3 install.py --apply
    python3 install.py --i3 --apply

The default applies Fish conf.d, Vim, Neovim, tmux and an optional Bash snippet. Add `source ~/.config/provision/bash.sh` manually to Bash if wanted. Existing files and symlink targets are preserved. The optional i3 starter assumes i3 and rofi are already installed; the default Ubuntu GNOME session is unchanged. Git name/email and shell choice remain personal choices. Legacy configurations are retained under roles/*/files for reference, not loaded automatically.

Ansible compatibility:
    ansible-playbook -i localhost, local.yml --check
    ansible-playbook -i localhost, local.yml

Windows (current user, no existing profile overwritten):
    powershell -NoProfile -File windows/configure.ps1
    powershell -NoProfile -File windows/configure.ps1 -Apply

To merge an existing profile, inspect windows/profile.ps1 and add only the wanted functions. No execution-policy change is made. Restore historical PHP/i3 or legacy scripts only by deliberate manual review; old roles no longer apply them.

## Private skills only

    python skills.py export private/skills.zip
    python skills.py restore private/skills.zip
    python skills.py restore private/skills.zip --apply

The ignored archive contains user skill Markdown/text documentation and selected reference documents, not AI settings, credentials, chat history, system skills, installed binaries or scripts. Transfer privately. Skills requiring helper scripts or upstream packages must be reinstalled from trusted sources. Existing files are preserved.
