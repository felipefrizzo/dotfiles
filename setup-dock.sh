#!/bin/zsh

echo "\nSetup apps on dock..."
cd "${0:A:h}" || exit 1

eval "$(/opt/homebrew/bin/brew shellenv)"
command -v dockutil >/dev/null || brew install dockutil

python3 setup-dock.py
killall Dock
