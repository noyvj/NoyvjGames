"""The four threads put together."""

import council
import views_dev
import views_ilse
import views_rosa
from graph import make_story

VIEWS = ("ilse", "dev", "rosa")
THREADS = VIEWS + ("council",)

STORIES = {
    "ilse": make_story(views_ilse.FIRST, views_ilse.SCENES, views_ilse.ENDINGS),
    "dev": make_story(views_dev.FIRST, views_dev.SCENES, views_dev.ENDINGS),
    "rosa": make_story(views_rosa.FIRST, views_rosa.SCENES, views_rosa.ENDINGS),
    "council": make_story(council.FIRST, council.SCENES, council.ENDINGS),
}

PEOPLE = {
    "ilse": {"name": "Ilse Brandt", "short": "Ilse", "role": "Fruit farmer on the upper terraces", "mark": "leaf"},
    "dev": {"name": "Dev Okafor", "short": "Dev", "role": "The town's water engineer", "mark": "pipe"},
    "rosa": {"name": "Rosa Mendes", "short": "Rosa", "role": "Nurse at the clinic, mother of two", "mark": "cross"},
    "council": {"name": "The Council", "short": "Council", "role": "Day seven, in the chair's seat", "mark": "table"},
}
