#!/bin/zsh
printf "\nInstalling Homebrew\n"
export HOMEBREW_CASK_OPTS="--appdir=/Applications"
cd "${0:A:h}" || exit 1

if [ ! -x /opt/homebrew/bin/brew ]; then
  NONINTERACTIVE=1 /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
fi

eval "$(/opt/homebrew/bin/brew shellenv)"

brew tap anomalyco/tap
brew trust anomalyco/tap

printf "\nInstalling applications from homebrew\n"
brew bundle --file "$PWD/Brewfile"
bundle_exit=$?

printf "\nCleanup brew formulas\n"
brew cleanup --prune=all

exit $bundle_exit
