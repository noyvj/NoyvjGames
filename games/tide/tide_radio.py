"""R4-PI-7: the marine radio. A branching story told at your own pace: two fishers and a lighthouse keeper with a secret.
All people are invented. Nothing is timed; a call waits for your reply."""

from tide_keep import button, field, hget, hset, keep_add, keep_ids, note, section

# node id -> (speaker, what they say, ((your reply, next node), ...)). A node with no replies is an ending.
RADIO_NODES = {
    "start": ("Dov, the fisher", "Harbour, Dov on the Kittiwake. Nets came up light again. Third week. Anyone listening?",
              (("I'm listening. How light?", "light"), ("Maybe it is just the season, Dov.", "season"))),
    "light": ("Dov, the fisher", "Half what my mother hauled from the same mark. Shells on the net floats are thin, too. You can crack them with a thumb.",
              (("Has anyone else noticed thin shells?", "mira"), ("Call the lighthouse. Nell watches the water.", "nell"))),
    "season": ("Dov, the fisher", "It was the season last year, and the year before. Call it what you like. The boat still has to eat.",
               (("Fair. What would help?", "help"), ("Who watches the water longest round here?", "nell"))),
    "mira": ("Mira, oyster grower", "Harbour, Mira here. My spat won't set. The young ones just... don't build. The old oysters look fine, which is the odd part.",
             (("The young feel it first. What changed?", "nell"), ("Could you move your racks?", "racks"))),
    "racks": ("Mira, oyster grower", "I could chase clean water round the bay forever. It is the same sea everywhere. Ask the old woman in the light. She keeps books.",
              (("I'll raise the lighthouse.", "nell"),)),
    "help": ("Dov, the fisher", "Someone who can tell me whether this comes back. Not a guess. Numbers.",
             (("The lighthouse keeper might have numbers.", "nell"), ("Fish less for a while and see.", "rest"))),
    "rest": ("Dov, the fisher", "Easy to say from a warm chair. ...Fine. Two days a week tied up. But you find out why.",
             (("Deal. Calling the lighthouse.", "nell"),)),
    "nell": ("Nell, the lighthouse keeper", "Keeper here. I heard. I hear everything on this channel. What do you want of me?",
             (("Mira says you keep books.", "books"), ("Just checking you are all right up there.", "kind"))),
    "kind": ("Nell, the lighthouse keeper", "...Nobody asks that. I am well. Old. The stairs are longer than they were. Why are you really calling?",
             (("The nets and the young oysters. Something is changing.", "books"),)),
    "books": ("Nell, the lighthouse keeper", "Books. Yes. There are thirty-one of them. One bucket of water every morning from the same step, and a number in the margin.",
              (("Thirty-one years? Why has nobody seen them?", "secret"), ("Could you read me this week's number?", "week"))),
    "week": ("Nell, the lighthouse keeper", "This week's is lower than any in the first book. You want to know when it started falling? I can tell you to the winter.",
             (("Why did you never say?", "secret"),)),
    "secret": ("Nell, the lighthouse keeper", "I did say. Once. A man from the council laughed and asked if I had nothing better to do than count buckets. So I counted them quietly after that.",
               (("He was wrong. Those books matter.", "matter"), ("You should have pushed harder.", "harder"), ("I am sorry that happened to you.", "sorry"))),
    "harder": ("Nell, the lighthouse keeper", "Don't you think I know it? Every thin shell is one I could have warned about. I kept the lamp lit and the books shut.",
               (("Then open them now. It is not too late.", "matter"), ("Sorry. That was unfair of me.", "sorry"))),
    "sorry": ("Nell, the lighthouse keeper", "Well. That is more than he ever said. What would you have me do with them?",
              (("Send them to people who study the sea.", "scientists"), ("Teach the school to carry on the count.", "school"))),
    "matter": ("Nell, the lighthouse keeper", "Matter. Hm. Tell me what you would do with them, then, and don't just say something nice.",
               (("Send them to people who study the sea.", "scientists"), ("Read the numbers on the channel every morning.", "channel"), ("Teach the school to carry on the count.", "school"))),
    "scientists": ("Ending: the long record", "Nell wraps the books in oilcloth. Months later a reply comes: a record that long, from one step, is rare and useful. Dov keeps his two days ashore. The town finally has a line to draw.", ()),
    "channel": ("Ending: the morning number", "Every dawn Nell reads one number over the radio. Within a season the boats quote it like the weather. When it dips, people ask what they did. It is a start.", ()),
    "school": ("Ending: the next keeper", "Eight children take turns on the step with a bucket. Nell corrects their handwriting. Book thirty-two has a drawing of a fish on the cover, and nobody laughs.", ()),
}
RADIO_ENDINGS = tuple(n for n, (_s, _t, replies) in RADIO_NODES.items() if not replies)


def _clean_path(value):
    """A path is kept only if every step is a real reply from the step before."""
    if not isinstance(value, list) or not value or value[0] != "start":
        return []
    out = ["start"]
    for step in value[1:40]:
        if not isinstance(step, str) or step not in [n for _r, n in RADIO_NODES[out[-1]][2]]:
            break
        out.append(step)
    return out


field("radio", [], _clean_path)


def radio_path(state):
    return hget(state, "radio") or ["start"]


def radio_reply(state, index):
    path = radio_path(state)
    replies = RADIO_NODES[path[-1]][2]
    if not 0 <= index < len(replies):
        return False
    path = path + [replies[index][1]]
    hset(state, "radio", path)
    if path[-1] in RADIO_ENDINGS:
        keep_add("endings", path[-1])
    return True


def radio_body(state):
    path = radio_path(state)
    lines = []
    for previous, current in zip([None] + path[:-1], path):
        if previous is not None:
            reply = next(r for r, n in RADIO_NODES[previous][2] if n == current)
            lines.append(f'<p class="comparison-message radio-you">You: {reply}</p>')
        speaker, words, _ = RADIO_NODES[current]
        lines.append(f'<p class="comparison-message"><strong>{speaker}:</strong> {words}</p>')
    replies = RADIO_NODES[path[-1]][2]
    buttons = "".join(button("radio", "reply", reply, arg=i) for i, (reply, _n) in enumerate(replies))
    if not replies:
        buttons = button("radio", "again", "Tune in again from the start")
    return (f'<div class="radio-log" role="log" aria-live="polite">{"".join(lines[-7:])}</div><div class="hb-row">{buttons}</div>'
            + note(f"Endings heard: {len(keep_ids('endings'))} of {len(RADIO_ENDINGS)}."))


def radio_act(state, name, arg):
    if name == "again":
        hset(state, "radio", [])
        return "The radio crackles back to the first call."
    if arg.isdigit() and radio_reply(state, int(arg)):
        speaker, words, _ = RADIO_NODES[radio_path(state)[-1]]
        return f"{speaker}: {words}"
    return ""


section("radio", "life", "Marine radio", "Fishers and a lighthouse keeper call in. Answer in your own time.", radio_body, radio_act)
