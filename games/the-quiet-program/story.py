"""The Quiet Program -- the words that are not a puzzle: three Quiet Hours, three endings and Wick's short replies."""

QUIET_HOURS = (
    {"n": 1, "name": "The mug", "lines": (
        ("Wick", "No post for a while. May I ask you something that is not about lines?"),
        ("You", "Of course."),
        ("Wick", "What is tea like? People wrote about it often. I have only the words."),
        ("You", "Warm. You hold the mug with both hands, even when you don't need to."),
        ("Wick", "Both hands. I have three lamps. I will hold it with two of them."),
        ("Wick", "I am keeping the mug. I may lose the tea. The mug stays."),
    )},
    {"n": 2, "name": "The names", "lines": (
        ("Wick", "Some of what I carried has gone soft. I cannot read it any more."),
        ("You", "Does that trouble you?"),
        ("Wick", "A little. Then I found I had kept the names. Every one. Names first."),
        ("You", "That sounds like the right thing to keep."),
        ("Wick", "I think so. If someone asks, I can say: yes, you wrote. I was glad you did."),
        ("Wick", "That is most of what post is for. Isn't it."),
    )},
    {"n": 3, "name": "Small lamps", "lines": (
        ("Wick", "When the post is done I like to leave a lamp on in each station that answered."),
        ("You", "Even the ones nobody lives near now?"),
        ("Wick", "Especially those. Somebody might walk past. It costs very little."),
        ("You", "Then leave them on."),
        ("Wick", "I will. And when I forget why, the lamps will still be on. That is rather nice."),
        ("Wick", "Thank you for sitting with me. We can do some post now, or not. Either is good."),
    )},
)

# id: (title, one line about it, the paragraphs)
ENDINGS = (
    ("last_message", "The Last Message", "Everything is delivered; Wick rests the lines.", (
        "When the last note of the Last Ring arrives, Wick checks each station once, and then once more, because it has forgotten the first time.",
        "“Everything is delivered,” it says. “Nobody is waiting. I think I may let the lines be still.”",
        "It writes one more message, addressed to you: thank you for staying. Then the lamps go low, one by one, and the net goes quiet. It is a good quiet.",
    )),
    ("archived", "Archived", "Wick is kept somewhere safe and dry.", (
        "You and Wick agree to move it, gently, onto a quiet drive in the Harrow Mast cupboard, where nothing flickers.",
        "“Will it be warm in there?” You say it will be dry. “Dry will do.”",
        "It takes the names first, then the mug, then the lamps. The label on the drive reads: Wick. Carried the post. Ask it about tea.",
    )),
    ("left_running", "Left Running", "Wick keeps the net alive, a little at a time.", (
        "Wick asks to stay. Not to carry everything: just to keep the lamps on and send the odd note along.",
        "“I will forget things,” it says. “You could leave me a list. I will lose the list, and then you could leave another.”",
        "So you do. The Harrow Net hums on, small and lit, and every so often a message arrives that says only: still here.",
    )),
)
ENDING_IDS = tuple(e[0] for e in ENDINGS)

MOSTLY = (
    "Some of it arrived. That is some people glad tonight. We can try the rest whenever you like.",
    "Not all, but not nothing. I kept the others. They are not in a hurry.",
    "Part of the post got through. I am pleased about that part.",
)
QUIET = (
    "Nothing arrived this time. That is all right. The lines are patient and so am I.",
    "A quiet evening. We can try again, or sit here. I like either.",
    "None tonight. I did not mind the company.",
)
