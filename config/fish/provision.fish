# Portable interactive defaults; no package downloads or PHP paths.
if status is-interactive
    set -gx EDITOR vim
    if type -q nvim
        set -gx EDITOR nvim
    end
    set -gx VISUAL $EDITOR
    fish_add_path --path "$HOME/.local/bin" "$HOME/.local/share/provision/node/current/bin" "$HOME/.local/share/provision/npm/bin"
    set -g fish_color_cwd 87d7ff
    set -g fish_color_user F08080
    function gs
        git status $argv
    end
    function gco
        git checkout $argv
    end
    function ga
        git add $argv
    end
    function gl
        git log --oneline --graph --decorate $argv
    end
    function mkcd
        if test (count $argv) -ne 1
            return 2
        end
        mkdir -p -- $argv[1]; and cd -- $argv[1]
    end
    function w
        mkdir -p "$HOME/work"; and cd "$HOME/work"
    end
end
