#!/bin/sh
# One scheduled wake on the Mac: the model named in resident/data/settings.json (fake if there is none), then sync.
# Run by the launchd job (com.noyvj.resident.plist) or by hand. It works from wherever the repo is.
cd "$(dirname "$0")/../.." || exit 1
exec /usr/bin/python3 -m resident.wake --provider settings --sync --quiet
