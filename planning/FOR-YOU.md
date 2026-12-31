# For You — Things Only You Can Do, and Questions I Need Answered

I check this file whenever I'm doing site work. Two kinds of entries live here:

- **Action items** — real-world steps only you can take (an external account signup, a decision that needs your own login/credentials). Each one says why it's needed, exactly how to do it, and what to tell me afterward so I can pick the work back up.
- **Questions** — decisions I can't make for you. Type your answer directly under the `**Your answer:**` line for that question.

**Once you've done an action item or answered a question, I remove that whole entry the next time I'm in here** — so this file only ever shows what's still actually open. Nothing is ever silently dropped: once handled, the substance moves into the relevant commit, doc, or `planning/TODO.md`/`LATER.md` line, same as everything else. If you want to double check what got removed, `git log -- planning/FOR-YOU.md` has the full history.

---

## Action items

### 0. Clean up test rows my audit wrote to the live database

**Why:** during the 2026-10-06 playtest audit my random-click testing submitted some in-game feedback ("yes"/"no") rows and a few anonymous saves to production before I added a write-blocker. The API has no delete route, so only you can remove them (Neon SQL editor). Details and the exact SQL, with a preview query to run first, are at the bottom of `planning/AUDIT-261006.md`.

**Steps:** run the two `SELECT` previews, check the rows are test data (the date filter may also match real submissions from 5 Oct), then run the `DELETE`s. Tell me once done and I will remove this entry.

### 0c. PC version of every game: send screenshots when all are done

**Your answer (2026-10-07): later.** When every game has its Desktop layout (all 14 now have one, committed 2026-10-07; I have not taken the screenshots yet, they cost usage and I am saving it for the weekly reset), I send screenshots of all of them and you give your input. Nothing needed from you until then. Controller support: not yet; audio stays parked.

### 1. Apply for Google AdSense

**Your answer (2026-10-07): later.** Kept here so it is not forgotten.

**Why:** `planning/pwa-and-ads-setup.md`'s ad bar is already built and labeled everywhere on the site, wired up with placeholder IDs (`ca-pub-XXXXXXXXXXXXXXXX`) waiting for the real ones. The only blocker is the application itself, which needs your own Google account — I can't submit it for you.

**Steps:**
1. Confirm the hub is live over HTTPS at its real public GitHub Pages URL (it already should be — this is just a sanity check before applying).
2. Go to Google AdSense (google.com/adsense) and apply using that URL and your own Google account.
3. Approval can take anywhere from days to weeks — applying doesn't commit you to anything, so it's worth doing early even if you're not in a rush.
4. If AdSense asks you to add a verification snippet or an `ads.txt` file before/during review, hold off — send me the exact text they give you (see below) and I'll add it correctly rather than you hand-editing site files.

**What to tell me once you have it:**
- The `ca-pub-XXXXXXXXXXXXXXXX` client ID AdSense gives you.
- Your ad unit's slot ID.
- The exact `ads.txt` line, if AdSense gave you one.

I'll drop all of that into the ad bar and it goes live everywhere on the site at once, since it's a shared partial.

### 3. Which Warframe "meta" combos should the tracker pre-load?

**Why:** the build comparison ranks named combos by how close you are to finishing them. The Warframe Wiki names only one popular combo (the "177" Amp: Raplak Prism, Propa Scaffold, Certus Brace) and none for Zaws or Kitguns, and I will not invent community metas. You can already add your own in the tracker's "My combos" box.

**Your answer:** list any combos you want built in (name plus the parts), or say "just my own box is fine".

---

### Ch2. Chronicle: spot-check the weakest claims first: "Washington added 'so help me God'" (two of its three sources are opinion essays from one outlet)?

Open `games/chronicle/review.html` on the dev server and tell me keep, fix or drop.

### Ch3. Chronicle: spot-check the Sputnik to Apollo 11 cause link (no single source states the whole chain)?

Open `games/chronicle/review.html`; recommend keeping it labelled "contributing" unless you want it dropped.

### Ch4. Chronicle: spot-check the Lincoln-stayed-at-the-Wills-house claim (only NPS pages and one exhibition place him there)?

Tell me keep, fix or drop.

### Ch5. Chronicle: spot-check the Fort Sumter options claim (only two institutions) and the 1792 second-term decision (one Miller Center line plus one NCC line)?

Tell me keep, fix or drop for each.

### Ch6. Chronicle: are the 14 passage summaries in "Whose account?" fair and balanced in tone?

I wrote them from fetched page summaries, not whole pages, so a skim by you is the check.

### Sx1. Sound: please try the new generated sounds yourself (turn on "Sound effects made in code" in the hub Settings, then play Logic Gates, Hull Repair and Lighthouse) and tell me how they sound.

I cannot hear audio, so only you can judge it. Say "yes" if the tones are fine as they are. Otherwise say what to change in a comment: too loud or too quiet, too sharp or too dull, which cue (gate click, patch tone, bell, hum) or which game, and whether the Lighthouse hum should stay on by default.

### La8. Chronicle: three new draft sets (History of Computing with 8 claims, Ancient Greece with 7, History of Food with 3) have three sources per claim. Once they are built, will you skim them on `games/chronicle/review.html` and say which count as reviewed?

Recommended: yes. Mark Computing and Greece reviewed if the wording looks fair, and keep Food as a draft until it has more than 3 events. Say "later" to leave all three as drafts.

### He5. Herd: are the challenge-ladder medal thresholds right (decouple the herd 15 at ratio 0.5 with gold by round 9; cap profit with funds 350/430/500 after 20 rounds; poultry only score 0/100/200)?

Recommended: yes, try them and tell me.

### He6. Herd: are the six certification-crate prizes right (four keepsakes and two repeatable small perks)?

Recommended: yes.

### He7. Herd: are the disaster losses (25% and 20% of one round's income, each blunted by one lever) and the contract rules (a 3-round contract with no fee) what you wanted?

Recommended: yes.

### He8. Herd: should the rival ranches (GF-4 and GF-26's rival one-liners) be built after the backend community pool exists?

Recommended: yes, later with the backend items.

### Cm1. Champ: the seasonal strip (L-30) follows northern-hemisphere months. The course looks Australian: should "follow the date" use southern-hemisphere seasons?

Recommended: yes, southern hemisphere (the course is Australian), with a setting to switch.

### Cm2. Champ: are the mock-exam grade bands right (A at 85, B at 70, C at 55, otherwise "keep going")?

Recommended: yes for now; tell me the course's real bands later.

### Cm3. Champ: hardcore mode (L-25) is typed answers where a typed form exists, accents always count, and no hints, re-teach cards, deep-dives or slip undo. Is that what "strict" should mean?

Recommended: yes.

### Cm4. Champ: may Review and Proficiency get a stopwatch for the highlight reel's "quickest answer" (L-27)?

Recommended: no, keep Review untimed; the reel can use the practice screens only.

### Cm5. Champ: the farm decor (L-11) is now built as bought with watering coins, following your La3 answer. Is that right, or should it be earned by achievements instead?

Recommended: yes, keep it coin-bought.

### Tm1. Teach the Machine: the shelves still unlock when you clear any five of the eight on the previous shelf (as the plan said). Should every lesson be open from the start instead, as with the other games?

Recommended: yes, open from the start; I will change it carefully (save-compatible).

### Tm2. Teach the Machine: should the Fair Treatment About card get real two-sided AI Incident Database summaries? (I could not verify real cases, so it currently uses dated Wikipedia facts.)

Recommended: no, keep the dated Wikipedia facts.

### Tm3. Teach the Machine: are Ridge deck and Deep deck fine as the two invented groups in the fairness lessons?

Recommended: yes.

### Zg1. Zero-G Shift: should Restart also reset a bay's hint rungs? Today they stay, so the "Nothing Wasted" mark is lost for good on a bay once any hint is asked.

Recommended: keep hint rungs, but let a full Restart give the mark back (change it).

### Zg2. Zero-G Shift: the About page is fiction only (it names Sokoban and ice-sliding puzzles as inspiration). Should it get real sourced facts?

Recommended: no, keep it fiction-only.

### Zg3. Zero-G Shift: the hub tags are Space and Quick, with a "medium" session (about 20 minutes). Are those right?

Recommended: yes.

### Sl1. Slingshot: the "Double Assist" achievement means finishing two missions that each need a gravity assist (no single mission passes two planets). Should a mission needing two planet passes be built later?

Recommended: no, keep it as two assist missions.

### Bo1. Aftermath: the Compound Disaster boss can be switched on for normal and Extended Runs. Should it be limited to Extended Runs only?

Recommended: no, keep it on both.

### Af5. Aftermath: in every gauntlet the best line is "grow first, then buy nothing", because a growth unit pays 8 every event and a resilience unit saves only 2 to 3. Should gauntlets get twists (such as growth locked) so resilience matters?

Recommended: yes, add one twist to two of the four gauntlets and re-prove their pars.

### Af6. Aftermath: the mystery nodes sit beside the skill tree and do not appear on the skill map, so skill counts and achievements are unchanged. Is that right?

Recommended: yes, keep them off the map.

### Ti6. Tide: the Harbor Charter gives up to 17 marks (1 per finished run, up to 5; 1 per 3 achievements in a run, up to 6; 1 per 3 Harbor Trial stars, up to 6) and the whole tree costs 8. Are those rates right?

Recommended: yes, keep them.

### Ti7. Tide: a run that uses Charter perks (such as starting with sandbags) stays out of the Almanac, best score and library, like custom rules. Is that right?

Recommended: yes.

### Ti8. Tide: in the Harbor Trials the best plans buy defences straight away and then mostly wait, because Output pays back too slowly. Should some trials have a start where Output does pay back?

Recommended: yes, change two of the ten trials and re-prove their pars.

### Dr5. Drift: using votes or the emergency response now tags a run like Planner assist (as well as seasons, grants and advisors), so it stays out of tier bests. Is that right?

Recommended: yes.

### Lo5. Loop: the faint "best chain" line is judged by score, needs at least 4 cycles and skips assisted or custom-rules chains. Is that right?

Recommended: yes.

### Rp4. Dead Reckoning replay: watch-by-watch resumes, two-ship plans, par-plan runs and runs over 120 moves are not recorded, and the panel says so. Is that acceptable?

Recommended: yes.

### Th5. Thaw survey mode: each region sits on lean, middling or rich ground (feedback x0.8 / x1.0 / x1.3, income x0.9 / x1.0 / x1.25) and a survey costs 30 funds. Are those values right?

Recommended: yes, keep them.

### Th6. Thaw Director sandbox: you start with 4 points and gain 2 a round (cap 10); a volcano costs 3, soot 1, a heat dome 2. Is that allowance right?

Recommended: yes.

### Th7. Thaw challenge ladder: several rungs end up with the same medal bands (about 5.2 degrees over 16 rounds) because dampening hits its 85% cap. Should those rungs be redesigned?

Recommended: yes, redesign the duplicates so each rung plays differently.

### Af7. Aftermath fog mode: the classic event schedule repeats every run, so a returning player can remember it. Should fog also shuffle the event order?

Recommended: no, keep the order and numbers as they are.

### Af8. Aftermath fog mode: should Early Warning and Mutual Aid reveal the next one or two events while fog is on?

Recommended: later, not now.

### Eh9. Evidence Hunt: the first trip back to the van is now free. Should later trips be free too?

Recommended: no.

### Rf3. Rule Finder: an old save that had already opened the Answer hint keeps any gold medal it earned. Should it be lowered to bronze like new play?

Recommended: no, never take an earned medal away.

### Gr6. Grid neighbour trading: I read your "2 units" interconnector limit as 2 units of 10 capacity (20 in total). Is 20 right?

Recommended: yes, a literal 2 capacity would be worth only about 3 funds a round.

### Gr7. Grid dispatch puzzle: skipping it earns the same revenue as solving it. Should it stay a no-risk learning puzzle?

Recommended: yes.

### Gr8. Grid dispatch puzzle: the original idea said better dispatch also cuts brownouts, which is not built (it only changes revenue). Should it cut brownouts too?

Recommended: no, keep it to revenue.

### Fr1. Friends: should "share with friends" switch on by itself when you accept a friend request?

Recommended: no, keep it off until you tick it.

### Fr2. Challenge links are in Signal only so far. Should Evidence Hunt, which already has shareable practice codes, be the next game to get them?

Recommended: yes.

### Fr3. I added three plain-language bullets to the terms page (friends, challenge links, followed games). Please read them on terms.html: are they right?

Recommended: yes, keep them.

### Lo6. Loop Lab: chains you closed before the Lab existed do not pay patents retroactively, so everyone starts the tree from zero. Is that right?

Recommended: yes.

### Lo7. Loop Autopilot: cycles it runs count toward achievements (it only opens after a closed loop). Should they?

Recommended: yes, keep it, since it is opt-in.

### Th8. Thaw challenge codes: a friend who takes over your run cannot save it, so their own save is never at risk. Is that right?

Recommended: yes.

### Ac1. High-contrast and easy-read switches are on the site settings page. Should each game's own Settings panel also have them?

Recommended: yes, a small addition per game.

### Ac2. Should those two readability switches follow your account to other devices? (This needs a small backend change.)

Recommended: yes.

### Ac3. Easy-read uses OpenDyslexic only if it is already installed, otherwise Verdana with wider spacing. Should the font file be added to the site so it looks the same everywhere?

Recommended: not yet, try the spacing version first.

### Gr9. Grid's "Play today's run" button now starts the new daily grid (weather on, career perks off, today's demand surges). Should it stay as the single daily button?

Recommended: yes, two daily buttons would confuse.

### Gr10. Should Grid's daily grid get an opt-in leaderboard (counting only runs without extras)?

Recommended: yes.

### Lo8. Should Loop's daily chain get an opt-in leaderboard?

Recommended: yes.

### So1. A run you share with friends stays until you remove it (one per game). Should it expire instead?

Recommended: no, keep it until you remove it.

### So2. Cameo unlocks (the hermit crab on Lighthouse, the fox in Herd) are remembered per device. Should they follow your account?

Recommended: not yet.

### So3. The community feed shows anonymous per-game "saved games played" counts (only when 3 or more) without anyone opting in. Is that fine?

Recommended: yes, nobody is identified.

### So4. Please read the new terms-page lines about shared run codes, claim reports and the activity feed before you push.

Recommended: read, then push.

### Dr6. Drift: runs that use Planner assist or perks still earn Legacy Points. Keep it that way?

Recommended: yes, perk runs are tagged as assisted and would otherwise earn nothing.

### Dr7. Drift Hard Mode (only 80/65/50% of newcomers who could integrate in a round do) barely troubles a strong balanced plan. Leave the numbers until you have played it?

Recommended: yes, adjust after playtesting.

### LL1. Last Line: play it (not on the hub yet, open games/last-line/ on a local server). Does the difficulty feel right? Bows alone stop being enough around gardens 6 to 9.

Recommended: fine as it is unless it feels unfair to you.

### LL2. Last Line: "New Game" on the opening screen keeps a run in progress; only "New endless run" starts over. Should "New Game" reset the run instead?

Recommended: keep it, so nobody loses a run by accident.

### MM1. Material Match (not on the hub yet): the cheap / fair / dear price tags are invented for the game. Keep them?

Recommended: keep them, as long as the game says they are invented.

### MM2. Material Match: some strength figures are single-fibre values (cotton, wool, bamboo) and the About page says so. Is that acceptable?

Recommended: yes, since it is labelled.

### MM3. Material Match: the griddle brief asks for strength "at most" 200 MPa so that only cast iron fits. Is that acceptable?

Recommended: yes unless the wording reads oddly when you play it.

### OC1. Overclock (not on the hub yet): difficulty is on the easy side. A player who looks one turn ahead clears 11 of 12 sectors. Keep it, or raise enemy health and tighten par?

Recommended: keep it (you asked for games that are easy to 100%).

### Oh1. Resident (Ohm): create its account on the site with a username starting `aitest` (keeps its saves out of statistics), then put the sign-in in `.resident-account` (format in resident/README.md). Done?

Recommended: do it when you want Ohm to have save files; everything else works without it.

### Oh2. Resident (Ohm): the learned-only rule is in, but Ohm still starts with a grudge against one Signal corner (A1), as the plan says. Keep that starting grudge?

Recommended: drop it, so every dislike comes from play.

### BB1. Binary Bakery (not on the hub yet): serving an order after using the Answer hint still counts, including for the "Quick Hands" achievement. Keep it?

Recommended: keep it (you like games that are easy to 100%).

### OM1. Orbit Maths (not on the hub yet): the "Rocket Standing" achievement duplicated "All Forty", so it now means finishing half of every part. OK?

Recommended: yes.

### OM2. Orbit Maths: the real-figure sheets use stored, dated figures (NASA and SpaceX pages block browser reads; the Falcon 9 figures come from Wikipedia). OK?

Recommended: yes, since each figure is dated and sourced.

### QA1. Query the Archive (not on the hub yet): add Easy/Normal/Hard? Its plan has no difficulty setting.

Recommended: no, the hint ladder already covers it.

### QA2. Query the Archive: after "Fresh page", slips you file again still count toward the "Clean Search" and "Exact Words" achievements. Keep?

Recommended: keep it (you like games that are easy to 100%).

### RS1. Repair the Ship's Code (not on the hub yet): the bug cards cite Wikipedia, not the ESA/NASA reports the plan names. Is that enough?

Recommended: yes for now; swapping in the original reports can be a later pass.

### PM1. Pattern Match (not on the hub yet): "Thirty Par" needs par on 30 of the 36 tapes. Keep 30, or require all 36?

Recommended: keep 30 (you like games that are easy to 100%).

### PM2. Pattern Match: par is the shortest pattern found, so it can be shorter and odder-looking than the shown answer. Is that OK?

Recommended: yes, as long as the shown answer is enough to clear the tape.


### Cm6. Champ: should a right answer in the village also water its plot, as Market day and Voyage do? (Now it only adds to the practice score, like the crossword.)

Recommended: yes.

### Af9. Aftermath: an Extended Run pays far more knowledge than a 7-event run (about 10 times the resources). Scale its knowledge down with the custom-rules multiplier?

Recommended: yes.

### Af10. Aftermath's Mutation of the Day uses gentler numbers than the TODO example (the example paid about 46% more than a normal run). Keep the gentler ones?

Recommended: yes.

### Th9. May the backend keep a "degrees saved" field for the daily Cold Case, so Thaw can show how you compare (GG-7)?

Recommended: yes.

### Au1. Thirteen games had promised "no sound". They now have the optional chimes too, off by default, and the wording says no sound unless you turn it on. Keep them?

Recommended: yes.

### He9. Should Herd runs that use the new work split still count on the leaderboard?

Recommended: yes, the effect is small and the even split changes nothing.

### He10. The rival ranches (GF-4) are built even though He8 was unanswered, using the existing community numbers. Keep them?

Recommended: yes.

### He11. Should Herd's Ranch of the Week (GF-6) be a local weekly challenge with your own history only, until a backend board exists?

Recommended: yes.

### Fg-R1. Fog Rescue: chapters open after 5 woods of the one before (your usual rule is everything open). Keep the gate, since it brings in the creatures one at a time?

Recommended: yes, keep it.

### Fg-R2. Fog Rescue: a flame mark earned on Easy (up to two extra lanterns) counts the same as on Normal. Is that fine?

Recommended: yes.

### Ww1. Water Works: chapters stay locked until 5 valleys of the chapter before are settled. Keep that?

Recommended: yes.

### Ww2. Water Works: chapters 1 to 4 also have a milder dry year (the plan only named it for chapter 5). Keep it?

Recommended: yes.

### Dg1. Derelict Garden: the "Moss Approves" achievement needs 1,000 fixture placements, far more than finishing the game takes. Lower it to 200?

Recommended: yes.

### Mr1. Memory Archivist: after you have played a bank or two, should later banks give fewer direct "after:" clues if it feels too easy?

Recommended: yes, but only after playing.

### An1. Anomaly Catalogue: floors open at 3 of 4 rooms, as the plan says (your usual rule is everything open). Keep that?

Recommended: yes.

### Fb1. Food Bank: should trying a food a household cannot eat keep counting against "Allergy Safe" until that week is restarted?

Recommended: yes.

### Fb2. Food Bank: seasons stay locked until four weeks of the one before are covered. Keep that?

Recommended: yes.

### Hb1. Housing Board: should a fillable empty home always block acceptance unless marked "may be held"?

Recommended: yes, otherwise doing little often passes.

### Hb2. Housing Board: the chapter facts mix England, EU and US figures. Keep that until country settings exist?

Recommended: yes.

### TL1. The two-player game listed as Keep Talking is called Tern Locker (not on the hub yet). Keep the name?

Recommended: yes.

### TL2. Tern Locker: the "Together" achievements can be earned alone by using two screens. OK?

Recommended: yes, so nobody needs a second person to reach 100%.

### US1. Undersleep (not on the hub yet): you can retire a character after 14 days, not the 30 the plan said. Keep 14?

Recommended: yes, 30 days is a long grind for one badge.

### US2. Undersleep: a story hands over to the next person only after two of your own days. Keep that?

Recommended: yes.

### DS1. Dream game: open the building spike (planning/dg-spike/) on your iPhone, tap Measure and tell me the numbers. Done?

Recommended: do it when you have a minute; only simulated timing exists so far.

### DK1. Dream game: keep the keeper names Bram, Sorrel, Odile, Teasel, Fitch and Wenna, and Tend for the caretaker?

Recommended: yes.

### DK2. Dream game: the settlers left because they asked too much of the caretaker. Is that the reason you want?

Recommended: yes; it ties the leaving to the character you bring back.

### DK3. Dream game: at the end, should the caretaker get its own choice (tend again, join the town or rest) instead of simply mending?

Recommended: yes.

### DK4. Dream game: Fitch opens the caretaker without asking, which touches consent. Swap it for a gentler mistake (losing one of its parts)?

Recommended: yes.

### DH1. Dream game: keep fight medals on a separate optional shelf, so 100% never needs a fight?

Recommended: yes.

### DH2. Dream game: in a fight, do the keepers help you (rather than you going alone with tools they make)?

Recommended: yes.

### DH3. Dream game: is switching a machine off enough of a fight (no breaking machines for extra parts)?

Recommended: yes.

### DM1. Dream game: mines keep producing for 72 hours while you are away. Generous enough?

Recommended: yes.

### DM2. Dream game: you can swap a building specialisation later for a small cost. OK?

Recommended: yes.

### DM3. Dream game: Insight does not come from endless practice, so the skill tree stays finite and completable. OK?

Recommended: yes.

### PY1. Offline play: the site now downloads about 14 MB of Python the first time anyone visits, even if they only look at the hub (skipped when the browser asks to save data). Keep that?

Recommended: no, fetch it only once someone opens a game, which is lighter for visitors.

### LX9. Lexis: planets 4 and 5 accept synonyms as answers. Should planets 1 to 3 do the same?

Recommended: yes, so all five worlds judge answers the same way.

### TG1. Terminal Logs (not on the hub yet): the story has one gentle loss off screen, where the navigator's tether parts during a repair. Keep it?

Recommended: yes.

### FR1. Friends: a "hint nudge" from a friend only tells you they are cheering you on; it does not open a hint inside the game. Should it open the next in-game hint instead?

Recommended: no, keep it as a plain nudge.

### FR2. Friends: the items you can give are one "keepsake" per game, unlocked by your own achievements there. Are those the right items?

Recommended: yes.

### FR3. Friends: the shared community bar aims for 300 play days a month. Keep 300?

Recommended: yes, and lower it later if it never fills.

### FR4. Friends: the Terms page gained paragraphs describing board groups, nudges, keepsakes and the community bar. Have you read them and are you happy for them to go live on your next push?

Recommended: read them before pushing.

### LX10. Lexis: the sender descriptions on the Evidence board for planets 2 and 3 are a draft. Happy with them as written?

Recommended: yes, unless one reads oddly when you play it.

### SG5. Signal now has a hint ladder. Should using a hint affect your daily streak?

Recommended: no, hints stay free; the site's rule is that nothing is lost.

### QA9. The main list is down to the QA section, which you said to leave until closing time. Is it closing time, so I should start the code review, bug check, cleanup and load-time passes?

Recommended: yes.

### CO1. Canopy co-op: partners do not see each other's usernames. Keep them hidden?

Recommended: yes.

### CO2. Canopy saves now count towards the site median with no separate opt-in (only the combined figure is shown, and the Terms page says so). Is that acceptable?

Recommended: yes, it works like the existing community comparisons; say no if you want an opt-in switch.

### HE1. Herd on phones: swiping a lever card to buy it is built but switched off until you turn it on in the game. Should it stay that way?

Recommended: yes, so nothing is bought by an accidental swipe.

### TD1. Tide on phones: you can now drag either a seawall or a wetland onto the coast, and both count the same as one Adaptation unit. Is that all right?

Recommended: yes, they differ only in how they look, so no balance changes.

### CN1. Continuum's new low-power flat map on phones uses simple placeholder drawings. Is that good enough for now, or do you want them restyled?

Recommended: good enough for now; say restyle if the look matters for the assessment.

### GD1. Grid: splitting every round into a winter and a summer half (idea GR-4) would change the balance of the whole game. Should I build it, and only as an optional mode?

Recommended: yes, as an optional mode, so current saves and scores are unaffected.

### GD2. Grid: fault tracing (idea PG-17) adds a small "something flickered, check three instruments, name the cause" puzzle. Should it be optional, with a bonus and no penalty for skipping?

Recommended: yes.

### GD3. Grid: equippable parts for each plant, three slots, unlocked at fixed milestones (idea PG-20). Should the parts change the numbers, or only the look?

Recommended: small number changes, since you like looter-style choices, with a switch to turn the effects off.

### GD4. Grid: a Continental Grid endgame where several regions run together and numbers reach billions (idea PG-22). Build it as a separate mode that unlocks after finishing a normal game?

Recommended: yes.

### NY1. Canopy: should I add a Dome Garden level set on Mars (same forest rules with thin soil, a sealed dome and hardy wildlife)?

Recommended: yes, as separate levels, so the main game's numbers do not change.

### NY2. Canopy: should I add three ways to master the forest (Ranger, Naturalist, Planner), each with its own goals and badge?

Recommended: yes, as extra goals only, with no change to scores or current achievements.

### NY3. Tide: should I add a Europa dome harbour scenario under an icy moon's surface?

Recommended: yes, as a separate scenario with made-up numbers labelled as fiction.

### NY4. Herd: should I add three farm identities (Techie, Naturalist, Dealmaker), each with its own goals and badge?

Recommended: yes, as extra goals only, with no change to scores or current achievements.

### Lb1. Loadout Lab: each job has 1,296 possible builds (the plan guessed about 38,000). Enough?

Recommended: yes, keep it.

### Gl1. Glitch Hunter: signing off a room that still has a fault tells you so, with no penalty, so decoys can be found by trying. Keep it?

Recommended: yes.

### Sm1. Space Museum: three achievements (Many Games, New Arrivals, Donor) depend on playing other games. Keep them that way?

Recommended: yes, the museum percentage never needs them.

### Sm2. Space Museum: signed-out players' older save codes are not read. Leave it that way?

Recommended: yes, signing in covers it.

### Qp1. The Quiet Program: endings open once the last Evening is delivered. Should they need all 30?

Recommended: no, keep the last Evening only.

### Nc1. Night Cameras: opening the answer suggestion does not lower the seal. Keep suggestions free?

Recommended: yes.

### Ts1. Three Sides of the Story: the Council is open from the start, and Compare shows every played side at once. Keep both?

Recommended: yes.

### Un1. Undersleep: the check-in's Rhythm extra only shows on the meter and changes no stars or pay (a real bonus would put check-in-derived numbers into saves). Keep it that way?

Recommended: yes.

### So5. SOL: your earlier answer was Mars start first, Venus later; the Venus start is now built. Keep it?

Recommended: yes.

### Sw1. Two swipes outside your swipe list also change something: Grid "swipe right to build" (off unless turned on) and Robot Script "swipe left to delete" (with Undo). Keep both?

Recommended: yes.

### Wk4. The weekly challenge card now starts folded on every Desktop page, because open it covered main buttons. Keep that?

Recommended: yes.

### Dg9. Dream game (design in `planning/DG-7-INTERCONNECTED.md`): should parcels and shared fights give real resources, or decorations only?

Recommended: small real resources, about a tenth of one building task per parcel.

### Dg10. Dream game: should shared fight sites be friends only, or also joinable by invite code?

Recommended: friends only to start.

### Th1. Thaw: after a run ends, the focus view's Invest is disabled but the main and B/C buttons still work. Should they all be disabled?

Recommended: yes, disable them all.

### Th2. Thaw: supply crates can go past the ladder's unit limits and closed Monitoring. Keep that?

Recommended: yes, a crate is a gift.

### Af1. Aftermath: an old run number that was already paid pays nothing when replayed. Should the page say why?

Recommended: yes, one short line.

### So6. SOL is over its load-size budget (set before the round 4 features). Raise the budget, or load the "More" views only when opened?

Recommended: load them only when opened.

### So7. SOL: loaded saves now cap buildings at 100,000 per world (huge numbers froze the panels). OK?

Recommended: yes.

### So8. SOL: should trade routes be able to point at worlds that are still locked?

Recommended: no, unlocked worlds only.

### Gd1. Grid: should loading a save that has no regional grid disconnect the one you have?

Recommended: yes, a loaded save replaces everything.

### Gd2. Grid: delete four functions that only tests use (listed in `games/grid/QA-NOTES.md`)?

Recommended: yes.

### Dr9. Drift: edited or very old saves are now limited to 5,000 rounds so the page cannot freeze. OK?

Recommended: yes.

### Sv1. Every site update makes returning visitors re-download the offline files (about 9 MB zipped). May the worker only re-fetch files that actually changed?

Recommended: yes.

### Sv2. Live Wikipedia, GBIF and PubChem facts are shown from the saved copy first. Keep?

Recommended: yes.

### CR1. Chronicle: the world mosaic is built as one map. Should I now add the maps of different eras you asked for?

Recommended: yes, a few broad eras with the same simple coloured shapes and no borders, filled by the puzzles you have already solved.

### HQ1. Herd: with the free extras (golden cows, policy cash, feed blends), one bird can still win the flock gold medal. Should I change the rule so the extras do not count towards it?

Recommended: yes, so the medal reflects the flock you built. Medals already earned stay.

### HQ2. Herd: the "buy 2 cows" event counts as one purchase, so one cow counts as bought in round 1. Should I fix it?

Recommended: yes.

### HQ3. Herd: barn-robot parts can be earned again by loading an old save. Should I stop that?

Recommended: yes, keeping every part you already have.

### HQ4. Tide: storm surge stops growing after the 20th storm, because only 20 storms are logged. Should it keep growing?

Recommended: no, keep the cap, since it stops long runs becoming unwinnable.

### HQ5. Lexis: the Glyph Museum marks which of your guesses are correct, although the game's own rules say it should not. Should the marks stay?

Recommended: no, remove the marks, so the museum does not give answers away. The other choice is to keep them and update the rule.

### HQ6. Le Champ de Mots: the word catalogue still loads all at once (about 64 KB compressed). Should it stay unsplit?

Recommended: yes, since splitting it risks losing progress for little speed.

### HQ7. Le Champ de Mots: the five older minigames each have their own code. Should they be merged onto one shared base?

Recommended: no, not now, since they work and the change would not be visible to you.

### HQ8. Chronicle: on phones, the "Three goals" strip stays on screen while you scroll and takes about an eighth of the height. Should it stay stuck to the top?

Recommended: no, let it scroll away, so the puzzle gets the whole screen.

### HQ9. Chronicle: two new draft history sets (history of computing, space race) are built with three sources per claim, but you have not read them. Will you check them before Chronicle goes on the hub?

Recommended: yes, together with the Pepys and Tordesillas text, looking hardest at claims that rest on magazine sources. The claims are saved snapshots dated 27 December 2026, not live reads.

### HQ10. Each site update makes a returning visitor's browser download the whole offline copy again (about 9 MB). Should it fetch only the files that changed?

Recommended: yes. It is just as fresh and uses far less data. A test currently requires the full download, so I would change that test.

### HQ11. The live facts some games read (Wikipedia, GBIF, PubChem) are shown from the saved copy first, so they are one visit old. Should the site fetch a fresh copy first and use the saved one only offline?

Recommended: yes.

### HQ12. The dream-game puzzles (eleven sets of six, one per place in the dream game) are all built but not listed on the hub. Will you try a few and say whether to list them?

Recommended: yes, try them after your next push at `games/workshop-joinery/`, `games/sawmill-stack/`, `games/mine-veins/` and `games/library-catalogue/` (the other sets start `farm-`, `bench-`, `apothecary-`, `observatory-`, `tavern-`, `smithy-` and `healer-`). List them only if the feel is right, since the dream game will reuse them. Each set also has a few small feel questions in its plan file (`planning/workshop-plan.md`, `sawmill-plan.md`, `mine-plan.md`, `library-plan.md`, `farm-plan.md`, `bench-plan.md`, `apothecary-plan.md`, `observatory-plan.md`, `tavern-plan.md`, `smithy-plan.md`, `healer-plan.md`).

### HQ13. Two of the dream-game puzzles (Floor Plan's big houses and Forest Survey's biggest woods) have squares a bit small for a finger on a narrow phone. Is that acceptable?

Recommended: yes, they are still tappable and shrinking the puzzles would lose the harder levels.

### HQ14. In the sawmill's Grain Reading puzzle, each face is also described in words under the picture, which helps screen readers but makes it easier. Keep the words always shown?

Recommended: no, show them only when a "describe pictures" setting is on.

### HQ15. The party table (phones as controllers for friend-night games) needs phones that are not signed in to talk to the server using only a join code. Should I allow that?

Recommended: yes, with short-lived codes, set buttons only, no typing and no names. It is the only way guests can join without accounts.

### HQ16. Is it worth packaging the site as a desktop and phone app? It needs signing and, for phones, app store accounts that cost money.

Recommended: no, not now. The site already installs from the browser and works offline.

### HQ17. Each game's new "what 100 percent means" checklist shows secret achievements once you press a button to reveal them. Is that all right?

Recommended: yes, since nothing is shown unless you ask.

### HQ18. In the library's Margin Cipher puzzle, every word on the page can be tapped, so trying them all always works. Is it enough that solving on the first try is recorded as your best?

Recommended: yes, nothing is lost by exploring and the record still rewards reading.


### HQ19. 24 games log an error if the offline helper cannot start (for example when opened with no connection). Add the one-line handling to all 24 game pages? Auto mode blocked my bulk edit, so it needs your yes.

Recommended: yes. It is the same line six other games already have and changes nothing you see.

### HQ20. A Python process from 8 October (`drive.py pc.html highdef light`, process 98012) has been using a full processor core ever since. May I stop it?

Recommended: yes, unless you started it on purpose. It looks like a leftover browser-test script.

### HQ21. When a signed-in player has newer progress on this device than in their account, loading still brings in the older account save (a copy of the newer one is kept to restore). Should the newer one win instead?

Recommended: yes, keep whichever is newer and say which one was loaded.

### HQ22. In some games (Zero-G Shift for one), pressing New Game and then reloading brings the old progress back. Should New Game stay new after a reload?

Recommended: yes, and keep a copy of the old progress that can be restored.

### HQ23. Signing out or switching accounts leaves the progress and save code in the browser, so the next person on that computer could continue or save it. Should signing out clear them?

Recommended: yes, ask first and clear both, which protects shared computers.

### HQ24. The movie shelf needs a free TMDB key. Have you made one and added it to FastAPI Cloud as `TMDB_API_KEY`?

Make it at https://www.themoviedb.org/settings/api (choose the developer, non-commercial option), then add it in the FastAPI Cloud project's environment variables as a secret. Don't paste the key into the chat or the repository.
