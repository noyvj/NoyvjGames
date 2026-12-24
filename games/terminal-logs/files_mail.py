"""/mail and /med."""

from fs import f

f("mail/index.txt", """
MAIL SPOOL
Personal mail is held until the next relay window. Cal's filter sorts it.
Some letters here were never sent. Some were deleted and may be recoverable
with /bin/recover-spool.sh.
""", "mail cal spool")
f("mail/pim-to-cal.eml", """
From: Pim  To: Cal
You changed the panel code and did not tell me. I need that panel more than
you do. Yes I know: "not written down". Fine. I will remember it as the loop
that is fine, the loop that is not, and my age: A-B-58. Do not reply with a
lecture.
""", "pim codes panel")
f("mail/cal-to-pim.eml", """
From: Cal  To: Pim
Lecture follows.
(There is no lecture. There is a drawing of a padlock with a face.)
""", "cal pim")
f("mail/ruta-to-prof.eml", """
From: Ruta  To: Prof. Amundsen
If Cotter vents, I will have the only close images there are. I asked for nine
days. I did not ask what nine days cost. That is the captain's arithmetic.
I keep telling myself that.
""", "ruta cotter margin")
f("mail/ruta-to-captain.eml", """
From: Ruta  To: Ilse
Thank you. I know what you gave up to say yes.
""", "ruta ilse")
f("mail/benedek-to-home.eml", """
From: Benedek  To: Ana
The count: coffee for forty more days, flour for sixty, patience for about
twelve. Tell the children the basil is alive.
""", "benedek tray")
f("mail/benedek-to-noor.eml", """
From: Benedek  To: Noor
Teo left his supper again. Third time. I am a cook, not a doctor, so I am
telling a doctor.
""", "benedek teodor noor")
f("mail/noor-to-benedek.eml", """
From: Noor  To: Benedek
Thank you. Leave it covered. I am looking into it.
""", "noor teodor")
f("mail/teodor-to-lene.eml", """
From: Teodor  To: Lene Brask
Little sister, the planet is striped like your awful scarf.
Work is fine. I am being very careful. You would laugh at how careful.
I have a thing I have to tell someone and I keep practising on you.
""", "teodor lene")
f("mail/teodor-unsent.eml", """
From: Teodor  To: Ilse   (never sent)
Captain, the trims were not the approach. The tracker has been drifting and I
have been correcting by hand. If I tell you, I think they will take my rating,
and then I am not anything. I will tell you after I have fixed it.
""", "teodor tracker review")
f("mail/pim-to-ilse.eml", """
From: Pim  To: Ilse
For the record, since you like records: the seals will not love another month.
I am not saying no to Cotter. I am saying I have one spare.
""", "pim seals coolant")
f("mail/ilse-to-pim.eml", """
From: Ilse  To: Pim
Heard. After the pass. You may remind me once a day.
""", "ilse pim seals")
f("mail/noor-to-ilse.eml", """
From: Noor  To: Ilse
I need ten minutes about Teo. It is not only tiredness. I have seen something
I should perhaps not have seen, and I would rather you asked him than me.
""", "noor teodor ilse")
f("mail/ilse-to-noor.eml", """
From: Ilse  To: Noor
After Cotter. I promise. Let him have the pass, he has worked for it.
""", "ilse cotter noor")
f("mail/cal-to-noor.eml", """
From: Cal  To: Noor
The filter logs show the medical account reading crew mail. Tell me that is a
fault in my filter and I will happily fix my filter.
""", "cal noor copies")
f("mail/noor-to-cal.eml", """
From: Noor  To: Cal
It is not your filter. It was me. I was frightened for him. That is a reason
and not an excuse. The copies are in my locker. I will put it right.
""", "noor cal copies")

f("mail/ilse-to-lene-notes.eml", """
CAPTAIN'S NOTES toward a letter to Lene Brask
Do not write "nothing could have been done". It is not true and she will know.
Write what he did last: he made sure the rest of us could find home.
Write what I did: I moved the burn.
The finished draft was lost when I cleared the spool. Perhaps it can be got
back.
""", "ilse lene spool", door="desk")
f("mail/ilse-to-company.eml", """
From: Ilse Varga  To: Survey Office
You will want a single cause. I am not able to give you one honestly. There
is a list, and my name is on it more than once.
""", "ilse cause", door="desk")
f("mail/ilse-to-ilse.eml", """
A page the captain addressed to herself.
"You said: you are allowed to be wrong. Did he ever once see you be it?"
""", "ilse teodor", door="desk")

f("mail/returned-letters.eml", """
The copies are gone from the locker and each letter has gone back to its
owner's box with one line on top: "These were read by Noor. You should know."
It is the harder thing. It is what Noor wrote she would do.
""", "noor copies", made="purge-copies:return")
f("mail/outbound-queued.eml", """
QUEUE: one letter, Ilse Varga to Lene Brask, held ready for the beacon.
It begins: "Your brother made sure we could find home."
""", "ilse lene beacon", made="captain-draft:forward")
f("mail/kept-draft.eml", """
The draft is kept, unsent, where the captain can find it. She may want to
carry it to Lene's door herself. That is also a way of sending.
""", "ilse lene", made="captain-draft:hold")

f("med/readme.txt", """
MEDICAL
Routine records are open. The locker holds the private ones. Staff: you know
where the code is kept.
""", "noor codes")
f("med/sickbay-rota.txt", """
Checks every ten days: weight, sleep, eyes, a chat. The chat is the point.
""", "noor sleep")
f("med/stores.txt", """
Sleep aids: untouched. Plasters: Pim. Plasters: Pim. Plasters: Pim.
""", "pim noor")
f("med/day-200-check.txt", """
Day 200 checks. All well. T.B.: joked about the scarf. Good colour.
""", "teodor sleep")
f("med/day-220-check.txt", """
Day 220 checks. T.B.: says he sleeps. Does not. Asked me whether a rating can
be removed twice. Said it was a puzzle from a book.
""", "teodor review sleep")
f("med/day-230-check.txt", """
Day 230 checks. T.B. did not attend. Sent bread with Benedek as apology.
""", "teodor benedek")

f("med/locker-inventory.txt", """
LOCKER
  1 folder, copies of crew letters (see private notes)
  1 spare tracker clip, old pattern, flagged worn
  1 envelope from the captain: "Noor, you hold my desk code in case. It is
    the name of the moon we went for and the day we saw it: COTTER-240."
""", "codes cotter clip copies", door="med")
f("med/private-notes.txt", """
I copied his letters. Then Ruta's, to see if the worry was spreading. I told
myself it was medicine. It was me wanting to know.
""", "noor copies teodor", door="med")
f("med/sleep-log.txt", """
T.B. sleep, hours: 6, 5, 5, 3, 3, 2, 4, 2.
From day 212 onward it never goes above four.
""", "teodor sleep tracker", door="med")
f("med/transfer-record.txt", """
BOAT, medical: six fit to travel. Ruta: cold hands. Pim: cut thumb (plaster).
The captain asked for nothing and was given tea.
""", "boat ilse", door="med")

f("med/sample-fridge.log", """
The lab circuit is up. Sample fridge holding at -40. One vial labelled in
Ruta's hand: COTTER FROST, caught on the pass. "Do not open. Do admire."
""", "cotter ruta", made="restore-power:lab")
f("med/purge-record.txt", """
PURGE: copies of private mail deleted from the medical account. 41 items.
Cal's filter patched. Nobody else need ever read them.
""", "noor copies", made="purge-copies:delete")
