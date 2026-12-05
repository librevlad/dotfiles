# Source explicitly from ~/.bashrc if you use Bash.
export PATH="$HOME/.local/bin:$HOME/.local/share/provision/node/current/bin:$HOME/.local/share/provision/npm/bin:$PATH"
if command -v nvim >/dev/null 2>&1; then export EDITOR=nvim; else export EDITOR=vim; fi
export VISUAL="$EDITOR"
alias gs='git status'
alias gl='git log --oneline --graph --decorate'
mkcd() { [ "$#" -eq 1 ] && mkdir -p -- "$1" && cd -- "$1"; }
w() { mkdir -p "$HOME/work" && cd "$HOME/work"; }
