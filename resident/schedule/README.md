# Running Ohm once a day

Nothing here is installed. These are the files; turning the schedule on is your choice. Do it on **one** machine only.

First try the command by hand, from the repo folder: `sh resident/schedule/run-wake.sh`. It uses the model in
`resident/data/settings.json` (the free fake one if there is no file), publishes to your page, and writes nothing else.
The page needs `.ai-admin-token` in the repo folder (or `NOYVJ_ADMIN_TOKEN`).

To use the laptop's Ollama, make `resident/data/settings.json`:

    {"provider": "ollama", "ollama_host": "http://<laptop address>:11434", "ollama_model": "<model name>"}

## On the Mac (launchd, 18:00 each day)

From the repo folder:

    mkdir -p resident/data ~/Library/LaunchAgents
    sed "s|__REPO__|$PWD|g" resident/schedule/com.noyvj.resident.plist > ~/Library/LaunchAgents/com.noyvj.resident.plist
    launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.noyvj.resident.plist

* Run it now: `launchctl kickstart gui/$(id -u)/com.noyvj.resident`, then read `resident/data/schedule.log`.
* Turn it off: `launchctl bootout gui/$(id -u)/com.noyvj.resident`, then delete the file in `~/Library/LaunchAgents`.
* If the Mac is asleep at 18:00 the wake runs when it next wakes up. If it is shut down, that day has no wake, which is
  fine: Ohm does not count days.

## On the Windows laptop (Task Scheduler)

In a command prompt, with your own path to the repo:

    schtasks /Create /SC DAILY /ST 18:00 /TN "Ohm wake" /TR "\"C:\path\to\bcm206\resident\schedule\run-wake.cmd\""

* Run it now: `schtasks /Run /TN "Ohm wake"`. Turn it off: `schtasks /Delete /TN "Ohm wake" /F`.
* It needs Python (`py -3`) and its own copy of the repo. Its memories are local to that machine and merge with the
  Mac's only on the published page, so pick one home for Ohm.

## Notes

* Caps still apply: at most 2 wakes a day, 40 moves a game, 80 model calls a wake.
* A day with no wake changes nothing. Nothing Ohm writes mentions gaps, waiting or being missed (tested).
