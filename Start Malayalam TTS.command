#!/bin/bash
# Double-click in Finder to start the app. Close this window to stop it.
"$(dirname "$0")/start.sh" || read -r -p "The app stopped with an error. Press Return to close."
