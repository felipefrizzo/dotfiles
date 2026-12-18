# The following lines were added by Docker Desktop to add commands to your PATH.
export PATH="$PATH:$HOME/.docker/bin"
# End of Docker Desktop section.

eval "$(/opt/homebrew/bin/brew shellenv)"

export EDITOR="code"

export GOPATH="$HOME/workspaces/go/"
export PATH="$GOPATH/bin:$PATH"

# export PYENV_ROOT="$HOME/.pyenv"
# export PATH="$PYENV_ROOT/bin:$PATH"
# eval "$(pyenv init -)"
# eval "$(pyenv virtualenv-init -)"

if type brew &>/dev/null; then
  export PATH="$(brew --prefix openssl@3)/bin:$PATH"
  export PATH="$(brew --prefix sqlite3)/bin:$PATH"
  export PATH="$(brew --prefix curl)/bin:$PATH"

  export RUBY_CONFIGURE_OPTS="--with-openssl-dir=$(brew --prefix openssl@3)"

  source $(brew --prefix)/share/zsh-autosuggestions/zsh-autosuggestions.zsh
  source $(brew --prefix)/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
  source $(brew --prefix)/share/powerlevel10k/powerlevel10k.zsh-theme
fi

export TF_PLUGIN_CACHE_DIR="$HOME/.terraform.d/plugin-cache"
export JAVA_HOME=$(/usr/libexec/java_home 2>/dev/null)

. "$HOME/.aliases"
. "$HOME/.switch_version"
eval "$(jump shell)"
eval "$(atuin init zsh)"
eval "$(mise activate zsh)"

bindkey '^r' atuin-search
# bind to the up key, which depends on terminal mode
bindkey '^[[A' atuin-up-search
bindkey '^[OA' atuin-up-search

export AI_MEMORY_HOME="$HOME/.local/share/ai-memory"
export AI_MEMORY_DATA_DIR="$AI_MEMORY_HOME/data"
export AI_MEMORY_NATIVE_BIN="$AI_MEMORY_HOME/ai-memory"

export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export GODEBUG=asyncpreemptoff=1
[ -f "$HOME/.zprofile.fanatics" ] && source "$HOME/.zprofile.fanatics"
