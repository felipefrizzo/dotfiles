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
_su_list="$(softwareupdate -l 2>&1)"
_su_list_rc=$?
echo "$_su_list"
_recommended="$(printf '%s\n' "$_su_list" | grep '^\*' | grep -v -i 'macos' | sed 's/^\* Label: //')"
if [ $_su_list_rc -ne 0 ] && [ -z "$_recommended" ]; then
  echo "softwareupdate -l failed (exit $_su_list_rc) and no labels parsed." >&2
  exit $_su_list_rc
fi
if [ -z "$_recommended" ]; then
  echo "No non-OS recommended updates to install."
else
  _su_tmp="$(mktemp)"
  printf '%s\n' "$_recommended" > "$_su_tmp"
  while IFS= read -r _label; do
    echo "Installing: $_label"
    softwareupdate --install "$_label" --verbose
    _su_rc=$?
    if [ $_su_rc -ne 0 ]; then
      rm -f "$_su_tmp"
      echo "softwareupdate --install failed for: $_label (exit $_su_rc)" >&2
      exit $_su_rc
    fi
  done < "$_su_tmp"
  rm -f "$_su_tmp"
fi

if [ "$(uname -m)" = "arm64" ]; then
  echo ""
  echo "Installing Rosetta..."
  sudo softwareupdate --install-rosetta --agree-to-license
fi
