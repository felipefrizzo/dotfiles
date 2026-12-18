#!/bin/sh
echo ""
echo "Installing latest CLI Tools…"
if ! xcode-select -p >/dev/null 2>&1; then
  xcode-select --install
  echo "Accept the Command Line Tools dialog; waiting for it to finish..."
  until xcode-select -p >/dev/null 2>&1; do sleep 10; done
fi

echo ""
echo "Software Update..."
softwareupdate -ia --verbose

if [ "$(uname -m)" = "arm64" ]; then
  echo ""
  echo "Installing Rosetta..."
  sudo softwareupdate --install-rosetta --agree-to-license
fi
