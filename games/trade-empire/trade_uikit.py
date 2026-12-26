"""Small page helpers: HTML escaping, the reduced-motion and effects switches, and the notice toast."""

from js import document, setTimeout
from pyodide.ffi import create_proxy

import trade_runstate as runstate


def _reduced_motion_on():
    try:
        return bool(document.documentElement.classList.contains("reduce-motion"))
    except Exception:
        return False


def _effects_on():
    """J-31 -- the Settings "Effects" toggle (settings.js adds `.effects-off`
    to <html>). Effects are the optional flourishes: sale sparks, dock pulses
    and the ribbon unlock flourish. Reduced motion and the phone's battery
    saver also turn them off."""
    try:
        classes = document.documentElement.classList
        return not (classes.contains("effects-off") or classes.contains("reduce-motion")
                    or classes.contains("battery-saver"))
    except Exception:
        return True


# J8/J17 — a second, independent toast for lightweight gameplay nudges
# (a manual ship's arrival, a one-time first-automation callout) that
# are deliberately *not* achievements, kept as its own element/class/
# proxy so it can never collide with an achievement unlocking at the
# same moment (both can be on screen together, in different spots).
NOTICE_TOAST_DURATION_MS = 3000


def show_timed_toast(element_id, message, generation_name, duration_ms):
    """Shows `message` in the toast element and hides it after `duration_ms`. `generation_name` is the runstate
    counter of that toast, so only the newest timer hides it."""
    toast = document.getElementById(element_id)
    if toast is None:
        return
    visible = f"{element_id}--visible"
    toast.innerText = message
    toast.hidden = False
    toast.classList.add(visible)

    # Never destroy a still-pending timer's proxy: the browser would later
    # call it and Pyodide throws "Object has already been destroyed". Each
    # timer owns its own proxy and destroys it after firing; a newer toast
    # just bumps the generation so stale timers become no-ops.
    my_gen = getattr(runstate, generation_name) + 1
    setattr(runstate, generation_name, my_gen)
    holder = []

    def _hide():
        if my_gen == getattr(runstate, generation_name):
            toast.classList.remove(visible)
            toast.hidden = True
        holder[0].destroy()

    holder.append(create_proxy(_hide))
    setTimeout(holder[0], duration_ms)


def show_notice_toast(message):
    show_timed_toast("notice-toast", message, "_notice_hide_proxy_gen", NOTICE_TOAST_DURATION_MS)


def _html_escape(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
