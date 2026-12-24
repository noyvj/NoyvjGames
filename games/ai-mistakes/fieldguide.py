"""The Field Guide: twelve kinds of mistake, three pages each (what it is, how to spot it with a tiny picture, and a real-world note).

The pages of a kind open the first time you check a case of that kind. The real-world notes are reworded from the named pages, read on the
date given; nothing here is copied, and nothing about Pip or the cases is claimed to describe any real system. A picture is a row of
tiles the page draws: a = filled square, o = hollow circle, x = crossed tile, s = striped tile (scenery), q = question, d = dashed tile
(not in the pile), k = tag (a written label).
"""

import kinds

DATE_READ = "2026-12-24"


def _wiki(name, page):
    return {"title": name, "publisher": "Wikipedia", "url": "https://en.wikipedia.org/wiki/" + page,
            "api": "https://en.wikipedia.org/api/rest_v1/page/summary/" + page}


OVERFITTING = _wiki("Overfitting", "Overfitting")
KNN = _wiki("k-nearest neighbors algorithm", "K-nearest_neighbors_algorithm")
BIAS = _wiki("Algorithmic bias", "Algorithmic_bias")
HANS = _wiki("Clever Hans", "Clever_Hans")
DRIFT = _wiki("Concept drift", "Concept_drift")
BAG = _wiki("Bag-of-words model", "Bag-of-words_model")
BAYES = _wiki("Naive Bayes classifier", "Naive_Bayes_classifier")
SENSE = _wiki("Word-sense disambiguation", "Word-sense_disambiguation")
FLU = _wiki("Google Flu Trends", "Google_Flu_Trends")
LEAK = _wiki("Leakage (machine learning)", "Leakage_(machine_learning)")
SAMPLE = _wiki("Sampling bias", "Sampling_bias")

# kind -> (how to spot it, picture, picture in words, real-world note, sources)
PAGES = {
    "few": ("Count the pile. With a handful of examples, two details often move together by chance and Pip cannot tell them apart.",
            "ao", "A pile of just one square and one circle.",
            "Overfitting, where a model learns its examples too closely, is especially likely when training examples are rare. It can end "
            "up memorising them instead of learning something that carries over.", (OVERFITTING,)),
    "unbalanced": ("Count each answer. If one is several times more common, near-misses of that answer can outvote a perfect match.",
                   "aaaaaaao", "Seven squares and one circle.",
                   "In the basic nearest-neighbour vote, a much more common class tends to dominate among the neighbours. One remedy is to "
                   "give closer neighbours more weight.", (KNN,)),
    "wrong_label": ("Read each example's answer against its details. One that does not fit is a suspect.",
                    "aaxaa", "A row of squares with one crossed tile among them.",
                    "Labels given by people, and stand-in measurements, can carry human mistakes and assumptions into a system that then "
                    "repeats them.", (BIAS,)),
    "spurious": ("Ask which detail belongs to the thing and which belongs to the photo or place. Pip cannot tell the difference.",
                 "asasos", "Squares and circles, each next to a striped scenery tile.",
                 "A 'Clever Hans effect' in machine learning means answering from the wrong information: for example an image classifier "
                 "that reads text in a photo instead of looking at what the photo shows. Explainable-AI research tries to catch this.",
                 (HANS,)),
    "never_seen": ("Check every detail of the new one against the pile. A value no example has is a sign Pip is guessing.",
                   "aaaad", "Four filled squares and one dashed tile that is not in the pile.",
                   "A model trained on the features of some kinds of harmful software can fail when a new kind appears, because its "
                   "features are new to the model.", (DRIFT,)),
    "words": ("Read the whole sentence yourself, then look for 'not', 'hardly' or a figure of speech that Pip's counting cannot see.",
              "kkxk", "Word tags with one crossed out.",
              "Counting words throws away word order and most grammar, so 'man bites dog' and 'dog bites man' look the same to the "
              "counter.", (BAG,)),
    "overconfident": ("Find the examples that look exactly like the new one. If they disagree, certainty is not earned.",
                      "aoaq", "Identical tiles with different answers and a question mark.",
                      "Naive Bayes, a real counting method, is known for probability estimates that are far too sure of themselves, even "
                      "when its chosen answer is often right.", (BAYES,)),
    "ambiguous": ("Ask whether the question has two readings that a careful person would ask about first.",
                  "kqk", "Two word tags and a question mark.",
                  "Picking which meaning of a word is intended is a task of its own: 'pen' can be for writing or for keeping animals, and "
                  "'bass' can be a fish or an instrument.", (SENSE,)),
    "old_data": ("Compare the dates on the examples with anything that has changed since.",
                 "aaaoo", "Three squares marked older, then two circles marked newer.",
                 "Google Flu Trends (2008 to 2015) estimated flu from search queries and kept overestimating from 2011 to 2013. Google "
                 "said it revised its method; outside researchers, including Lazer and colleagues in 2014, said they could not work out "
                 "which search terms were used and that recalibrating it with recent health-agency figures would do much better.", (FLU,)),
    "leaked": ("Look for a detail somebody could only have written after knowing the answer: a sticker, a file name, a note.",
               "akakok", "Squares and circles each with a written tag.",
               "Leakage is using information in training that would not be available when the answer is needed, such as predicting a "
               "yearly figure from the monthly one. Test results look brilliant; real use does not.", (LEAK,)),
    "biased": ("Look only at one answer's examples. If they all share something, Pip may think that something is the answer.",
               "aaaaoo", "Four identical squares next to two circles.",
               "Sampling bias means some members of a group were more likely to be picked than others. Training data that under-represents "
               "a group can make a system work worse for it. Companies often keep their methods secret, researchers note that ideas of "
               "fairness can conflict, and affected users have reported losing access to accounts after recognition failures.",
               (SAMPLE, BIAS)),
    "right_wrong": ("Open Pip's working even when the answer is right. A right answer from a photo's background is a lucky one.",
                    "asaq", "A square next to scenery, then a question mark.",
                    "Hans, a horse in Germany in the early 1900s, seemed to do sums by tapping a hoof. Oskar Pfungst (published 1907) found "
                    "Hans was reading small unintended cues: 89% right when able to see someone who knew the answer, 6% when not.", (HANS,)),
}


def view(known):
    """One entry per kind, in order; the pages of a kind not yet spotted carry no text."""
    out = []
    for kind in kinds.IDS:
        found = kind in known
        entry = {"id": kind, "name": kinds.NAME[kind], "found": found, "pages": []}
        if found:
            spot, picture, words, note, sources = PAGES[kind]
            entry["pages"] = [
                {"title": "What it is", "text": kinds.ABOUT[kind]},
                {"title": "How to spot it", "text": spot, "picture": picture, "picture_words": words},
                {"title": "In the real world", "text": note,
                 "sources": [dict(s, date_read=DATE_READ) for s in sources]},
            ]
        out.append(entry)
    return out
