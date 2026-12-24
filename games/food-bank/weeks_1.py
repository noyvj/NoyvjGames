"""Food Bank -- the six weeks of season 1. Made by tools/design.py (do not edit the numbers by hand: change the tool and run it)."""

WEEKS = (
    {"id": 'w01', "season": 0, "name": 'The First Table', "volunteer": 'nell', "van": 2, "par": 10, "starred": False,
     "income": [13, 0, 0, 0, 0, 0, 0],
     "lots": [('tofu', 1, 1, 4), ('hummus', 2, 2, 4), ('apples', 1, 2, 6), ('soup', 3, 2, 7), ('salad', 1, 3, 5)],
     "families": [
         {"id": 'okafor', "need": {'staple': 2, 'protein': 2, 'veg': 1}, "wants": ['breakfast'], "days": {3: 'collect', 7: 'van'}},
         {"id": 'haddad', "need": {'staple': 1, 'protein': 1, 'veg': 1}, "wants": ['treat'], "days": {1: 'van', 4: 'van', 6: 'van'}},
         {"id": 'reyes', "need": {'staple': 2, 'protein': 2, 'veg': 1}, "wants": ['milk'], "days": {2: 'van', 3: 'collect'}},
     ],
     "plan": {
         'haddad': {"day": 4, "items": ['rice', 'beans', 'soup', 'jam']},
         'okafor': {"day": 3, "items": ['oats', 'oats', 'beans', 'hummus', 'soup']},
         'reyes': {"day": 2, "items": ['rice', 'rice', 'hummus', 'tofu', 'soup', 'milk']},
     }},
    {"id": 'w02', "season": 0, "name": 'Opening Doors', "volunteer": 'omar', "van": 2, "par": 10, "starred": False,
     "income": [13, 0, 0, 0, 0, 0, 0],
     "lots": [('ricecakes', 2, 1, 7), ('pbutter', 2, 3, 7), ('tofu', 3, 4, 7), ('yoghurt', 2, 4, 6), ('rice', 2, 5, 7)],
     "families": [
         {"id": 'ada', "need": {'staple': 2, 'protein': 1, 'veg': 1}, "wants": ['treat'], "days": {3: 'van', 4: 'van'}},
         {"id": 'lindqvist', "need": {'staple': 1, 'protein': 1, 'veg': 1}, "wants": [], "days": {1: 'van', 5: 'collect'}},
         {"id": 'santos', "need": {'staple': 3, 'protein': 2, 'veg': 2}, "wants": ['baby'], "days": {5: 'van', 6: 'van'}},
     ],
     "plan": {
         'lindqvist': {"day": 5, "items": ['rice', 'pbutter', 'carrots']},
         'ada': {"day": 3, "items": ['ricecakes', 'ricecakes', 'pbutter', 'carrots', 'jam']},
         'santos': {"day": 5, "items": ['rice', 'rice', 'rice', 'tofu', 'tofu', 'carrots', 'carrots', 'babyfood']},
     }},
    {"id": 'w03', "season": 0, "name": 'A Case of Beans', "volunteer": 'bea', "van": 2, "par": 9, "starred": False,
     "income": [12, 0, 0, 0, 0, 0, 0],
     "lots": [('lentils', 1, 4, 7), ('tomatoes', 2, 4, 7), ('soup', 1, 4, 7), ('salad', 2, 4, 6), ('bananas', 3, 5, 7)],
     "families": [
         {"id": 'kaur', "need": {'staple': 1, 'protein': 1, 'veg': 1}, "wants": [], "days": {5: 'collect', 7: 'van'}},
         {"id": 'rosa', "need": {'staple': 2, 'protein': 1, 'veg': 1}, "wants": [], "days": {2: 'van', 3: 'collect', 4: 'van'}},
         {"id": 'okafor', "need": {'staple': 2, 'protein': 2, 'veg': 1}, "wants": [], "days": {1: 'van', 3: 'van'}},
     ],
     "plan": {
         'okafor': {"day": 1, "items": ['rice', 'rice', 'beans', 'beans', 'carrots']},
         'rosa': {"day": 4, "items": ['rice', 'rice', 'lentils', 'salad']},
         'kaur': {"day": 5, "items": ['rice', 'beans', 'bananas']},
     }},
    {"id": 'w04', "season": 0, "name": 'Three Flights Up', "volunteer": 'kofi', "van": 2, "par": 9, "starred": False,
     "income": [12, 0, 0, 0, 0, 0, 0],
     "lots": [('bananas', 3, 1, 3), ('applesauce', 2, 3, 7), ('soup', 2, 3, 7), ('cheese', 2, 4, 7), ('peas', 3, 4, 7)],
     "families": [
         {"id": 'haddad', "need": {'staple': 1, 'protein': 1, 'veg': 1}, "wants": ['treat'], "days": {2: 'van', 3: 'van', 6: 'van'}},
         {"id": 'reyes', "need": {'staple': 2, 'protein': 2, 'veg': 1}, "wants": [], "days": {3: 'van', 6: 'van', 7: 'van'}},
         {"id": 'ada', "need": {'staple': 2, 'protein': 1, 'veg': 1}, "wants": ['treat'], "days": {5: 'van', 7: 'van'}},
     ],
     "plan": {
         'haddad': {"day": 6, "items": ['rice', 'cheese', 'peas', 'jam']},
         'ada': {"day": 5, "items": ['rice', 'rice', 'cheese', 'peas', 'jam']},
         'reyes': {"day": 3, "items": ['rice', 'rice', 'beans', 'beans', 'soup']},
     }},
    {"id": 'w05', "season": 0, "name": 'The Kettle Week', "volunteer": 'nell', "van": 2, "par": 9, "starred": False,
     "income": [12, 0, 0, 0, 0, 0, 0],
     "lots": [('tomatoes', 3, 2, 7), ('tuna', 1, 3, 7), ('cereal', 3, 4, 7), ('cheese', 2, 4, 7), ('salad', 3, 5, 7)],
     "families": [
         {"id": 'lindqvist', "need": {'staple': 1, 'protein': 1, 'veg': 1}, "wants": ['soft'], "days": {2: 'van', 7: 'van'}},
         {"id": 'santos', "need": {'staple': 3, 'protein': 2, 'veg': 2}, "wants": ['baby'], "days": {1: 'van', 2: 'van'}},
         {"id": 'kaur', "need": {'staple': 1, 'protein': 1, 'veg': 1}, "wants": [], "days": {6: 'collect', 7: 'van'}},
     ],
     "plan": {
         'santos': {"day": 2, "items": ['rice', 'rice', 'rice', 'beans', 'beans', 'tomatoes', 'tomatoes', 'babyfood']},
         'lindqvist': {"day": 7, "items": ['oats', 'cheese', 'salad']},
         'kaur': {"day": 6, "items": ['cereal', 'cheese', 'salad']},
     }},
    {"id": 'w06', "season": 0, "name": 'Friday Boxes', "volunteer": 'omar', "van": 2, "par": 9, "starred": False,
     "income": [12, 0, 0, 0, 0, 0, 0],
     "lots": [('yoghurt', 1, 2, 4), ('lentils', 1, 3, 7), ('bananas', 3, 3, 5), ('tomatoes', 2, 3, 7), ('soup', 2, 4, 7)],
     "families": [
         {"id": 'rosa', "need": {'staple': 2, 'protein': 1, 'veg': 1}, "wants": [], "days": {4: 'van', 6: 'van'}},
         {"id": 'okafor', "need": {'staple': 2, 'protein': 2, 'veg': 1}, "wants": [], "days": {3: 'van', 5: 'van'}},
         {"id": 'haddad', "need": {'staple': 1, 'protein': 1, 'veg': 1}, "wants": ['treat'], "days": {4: 'van', 5: 'collect'}},
     ],
     "plan": {
         'okafor': {"day": 3, "items": ['rice', 'rice', 'lentils', 'lentils', 'tomatoes']},
         'rosa': {"day": 4, "items": ['rice', 'rice', 'beans', 'tomatoes']},
         'haddad': {"day": 4, "items": ['rice', 'beans', 'bananas', 'jam']},
     }},
)
