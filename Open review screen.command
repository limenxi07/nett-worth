#!/bin/zsh
# Double-click this in Finder to open the review screen. Close its window when you are done.
cd "$(dirname "$0")"
page=http://127.0.0.1:8128/
if curl -s -o /dev/null $page; then
  open $page # it is already running in another window
else
  make review
fi
