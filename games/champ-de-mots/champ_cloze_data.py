"""The cloze stories' words (L-7): short paragraphs written by hand from vocabulary in the course, easiest first. Every gap
answer is a word of the catalog first taught at or before the story's own week (tests check it), and each wrong option is
wrong on grammar or meaning in that sentence, so there is one right answer. Pure data.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

# sequence: the week whose words the story needs. text: {1}, {2} ... mark the gaps. gaps[i]: the answer and the options
# (the answer included) shown in a fixed order. en: what the finished story says.
STORIES = [
    {
        "id": "lea", "title": "Léa se présente", "sequence": 9,
        "text": "Bonjour, je m'appelle Léa. J'{1} à Lyon et je {2} français et anglais. Mon frère {3} à Paris.",
        "en": "Léa says where she lives, which languages she speaks and that her brother works in Paris.",
        "gaps": [
            {"answer": "habite", "options": ["habite", "habites", "habitons"]},
            {"answer": "parle", "options": ["parle", "parles", "parlent"]},
            {"answer": "travaille", "options": ["travaille", "travailles", "travaillons"]},
        ],
    },
    {
        "id": "famille", "title": "La famille de Paul", "sequence": 9,
        "text": "Voici ma famille. Mon {1} s'appelle Marc et ma {2} s'appelle Anne. J'ai un {3} et une sœur.",
        "en": "Paul introduces his father Marc, his mother Anne, a brother and a sister.",
        "gaps": [
            {"answer": "père", "options": ["père", "mère", "sœur"]},
            {"answer": "mère", "options": ["mère", "père", "frère"]},
            {"answer": "frère", "options": ["frère", "mère", "fille"]},
        ],
    },
    {
        "id": "saisons", "title": "Les saisons et les mois", "sequence": 15,
        "text": "En {1}, il fait très froid et il neige. Après juin, c'est {2}. Le premier mois de l'année est {3}.",
        "en": "A cold, snowy season; the month after June; the first month of the year.",
        "gaps": [
            {"answer": "hiver", "options": ["hiver", "été", "printemps"]},
            {"answer": "juillet", "options": ["juillet", "mars", "décembre"]},
            {"answer": "janvier", "options": ["janvier", "août", "novembre"]},
        ],
    },
    {
        "id": "repas", "title": "Les repas", "sequence": 19,
        "text": "Au petit-déjeuner, je prends du {1} avec de la confiture et je bois du {2}. Au dîner, je mange de la {3}.",
        "en": "Bread and jam and a coffee for breakfast, then soup for dinner.",
        "gaps": [
            {"answer": "pain", "options": ["pain", "porc", "thon"]},
            {"answer": "café", "options": ["café", "riz", "jambon"]},
            {"answer": "soupe", "options": ["soupe", "pain", "fromage"]},
        ],
    },
    {
        "id": "hier", "title": "Hier", "sequence": 21,
        "text": "Hier, j'{1} regardé un film. Nous {2} mangé une pizza. Ma sœur a {3} une glace. Le serveur a {4} le dessert.",
        "en": "Yesterday: a film, a pizza, an ice cream and a waiter bringing dessert (all in the passé composé with avoir).",
        "gaps": [
            {"answer": "ai", "options": ["ai", "as", "a"]},
            {"answer": "avons", "options": ["avons", "ai", "ont"]},
            {"answer": "mangé", "options": ["mangé", "manger", "mange"]},
            {"answer": "apporté", "options": ["apporté", "apporter", "apporte"]},
        ],
    },
    {
        "id": "paris", "title": "À Paris", "sequence": 23,
        "text": "Hier, elle {1} arrivée à Paris. Je {2} allé au musée. Et mon frère est {3} à la maison.",
        "en": "She arrived in Paris, I went to the museum and my brother stayed at home (passé composé with être).",
        "gaps": [
            {"answer": "est", "options": ["est", "a", "ont"]},
            {"answer": "suis", "options": ["suis", "ai", "es"]},
            {"answer": "resté", "options": ["resté", "rester", "reste"]},
        ],
    },
]
