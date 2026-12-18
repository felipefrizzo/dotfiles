#!/bin/zsh
printf "\nInstalling oh-my-zsh...\n"

if [ -d "$HOME/.oh-my-zsh" ]; then
  echo "oh-my-zsh already installed"
  exit 0
fi

sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)" "" --unattended --keep-zshrc
