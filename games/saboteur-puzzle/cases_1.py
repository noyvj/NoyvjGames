"""Saboteur Puzzle -- chapter 1 cases, frozen by tools/make_cases.py (do not edit by hand; the tests re-prove each one)."""

import json

CASES = [json.loads(t) for t in (
    r'{"id":"c1n1","crew":["fenna","kasimir","ulla","yarrow"],"rooms":["engine","cargo","airlock","med"],"shifts":1,"failures":["airlock"],"scenes":[[2,0]],"roles":{},"log":[],"statements":[[0,"in",0,0,0],[1,"with",0,3,0],[2,"notin",0,0,0],[3,"in",2,0,0],[3,"apart",0,2,0]],"answer":[0],"world":[[2],[2],[0],[2]]}',
    r'{"id":"c1n2","crew":["tamsin","pim","nell","fenna"],"rooms":["galley","engine","cargo","airlock"],"shifts":1,"failures":["alarm"],"scenes":[[0,0]],"roles":{},"log":[],"statements":[[0,"notin",1,0,0],[1,"in",3,3,0],[2,"notin",1,2,0],[3,"in",1,2,0]],"answer":[2],"world":[[0],[2],[0],[3]]}',
    r'{"id":"c1n3","crew":["quill","vesper","ulla","kasimir"],"rooms":["bridge","galley","engine","cargo"],"shifts":1,"failures":["valve"],"scenes":[[2,0]],"roles":{},"log":[],"statements":[[0,"notin",1,2,0],[1,"in",3,1,0],[2,"in",2,3,0],[3,"notin",2,3,0]],"answer":[2],"world":[[2],[1],[2],[1]]}',
    r'{"id":"c1n4","crew":["mabs","amrit","fenna","nell"],"rooms":["engine","cargo","med","bunks"],"shifts":1,"failures":["valve"],"scenes":[[0,0]],"roles":{},"log":[],"statements":[[0,"in",1,3,0],[1,"in",2,1,0],[2,"in",3,3,0],[3,"in",1,2,0]],"answer":[0],"world":[[0],[2],[1],[3]]}',
    r'{"id":"c1n5","crew":["kasimir","sefa","mabs","otto","idris"],"rooms":["cargo","airlock","med","bunks"],"shifts":1,"failures":["fridge"],"scenes":[[2,0]],"roles":{},"log":[],"statements":[[0,"in",3,0,0],[1,"notin",0,1,0],[2,"with",0,2,0],[3,"in",4,1,0],[4,"in",2,1,0]],"answer":[1],"world":[[1],[2],[1],[0],[1]]}',
    r'{"id":"c1n6","crew":["pim","yarrow","vesper","tamsin","orsa"],"rooms":["engine","cargo","airlock","bunks"],"shifts":1,"failures":["airlock"],"scenes":[[2,0]],"roles":{},"log":[],"statements":[[0,"in",4,2,0],[1,"notin",4,0,0],[2,"in",4,0,0],[3,"in",3,2,0],[3,"apart",1,3,0],[4,"in",0,1,0],[4,"with",3,4,0]],"answer":[2],"world":[[1],[3],[2],[2],[2]]}',
    r'{"id":"c1n7","crew":["ulla","idris","amrit","otto","mabs"],"rooms":["galley","engine","cargo","med"],"shifts":1,"failures":["crane"],"scenes":[[2,0]],"roles":{},"log":[],"statements":[[0,"notin",1,2,0],[1,"notin",3,2,0],[2,"with",2,3,0],[3,"with",2,4,0],[4,"notin",0,2,0]],"answer":[2],"world":[[0],[3],[2],[0],[2]]}',
    r'{"id":"c1n8","crew":["rhee","vesper","orsa","quill","cato"],"rooms":["bridge","cargo","med","bunks"],"shifts":1,"failures":["log"],"scenes":[[0,0]],"roles":{},"log":[],"statements":[[0,"notin",1,0,0],[1,"in",2,2,0],[2,"in",0,2,0],[3,"in",3,2,0],[4,"in",3,3,0]],"answer":[4],"world":[[2],[2],[2],[2],[0]]}',
)]
