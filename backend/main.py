from typing import List, Optional
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import random
from collections import deque



app = FastAPI(title="Undo Playlist - Simple Version")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


playlist: List[str] = []
history: List[dict] = []
logs: List[str] = []

def log(msg: str):
    logs.append(msg)
    if len(logs) > 100:
        logs.pop(0)

def add_song(song: str, position: Optional[int] = None):
    if position is None or position < 0 or position > len(playlist):
        position = len(playlist)
    playlist.insert(position, song)
    history.append({"action": "add", "index": position})
    log(f"Add: '{song}' at index {position}")

def remove_song(index: int):
    if index < 0 or index >= len(playlist):
        raise IndexError("Invalid index")
    removed = playlist.pop(index)
    history.append({"action": "remove", "index": index, "song": removed})
    log(f"Remove: '{removed}' from index {index}")

def move_index(frm: int, to: int):
    song = playlist.pop(frm)
    if to > frm:
        to -= 1
    playlist.insert(to, song)
    return song

def move_song(frm: int, to: int):
    if frm < 0 or frm >= len(playlist):
        raise IndexError("Invalid from index")
    if to < 0 or to > len(playlist):
        raise IndexError("Invalid to index")
    song = move_index(frm, to)
    history.append({"action": "move", "from": frm, "to": to})
    log(f"Move: '{song}' from {frm} to {to}")

def undo_last(n: int):
    if not history:
        log("Nothing to undo")
        return
    n = min(n, len(history))
    for _ in range(n):
        action = history.pop()
        if action["action"] == "add":
            idx = action["index"]
            playlist.pop(idx)
            log(f"UNDO Add")
        elif action["action"] == "remove":
            playlist.insert(action["index"], action["song"])
            log(f"UNDO Remove")
        elif action["action"] == "move":
            move_index(action["to"], action["from"])
            log("UNDO Move")

class Add(BaseModel):
    song: str
    position: Optional[int] = None

class Remove(BaseModel):
    index: int

class Move(BaseModel):
    from_index: int
    to_index: int

class Undo(BaseModel):
    n: int

@app.get("/state")
def state():
    return {"songs": playlist, "logs": logs}

@app.post("/add")
def add(req: Add):
    add_song(req.song, req.position)
    return state()

@app.post("/remove")
def remove(req: Remove):
    remove_song(req.index)
    return state()

@app.post("/move")
def move(req: Move):
    move_song(req.from_index, req.to_index)
    return state()

@app.post("/undo")
def undo(req: Undo):
    undo_last(req.n)
    return state()




# ============================================
# Problem 2: Shuffle with Constraints
# ============================================

# We keep a separate list for this feature so it
# does not interfere with the Undo Playlist data.
shuffle_songs: List[dict] = []      # each item: {"title": str, "artist": str}
last_shuffle: List[dict] = []       # last shuffled result


# ---------- Pydantic models ----------

class ShuffleSongRequest(BaseModel):
    title: str
    artist: str


# ---------- Helper functions ----------

def artist_counts() -> dict:
    """
    Build a HashMap: artist -> how many songs they have.
    (Used just to show DS usage / for debugging or UI.)
    """
    counts: dict = {}
    for s in shuffle_songs:
        a = s["artist"]
        counts[a] = counts.get(a, 0) + 1
    return counts


def is_valid_order(order: List[dict]) -> bool:
    """
    Check that no two consecutive songs have the same artist.
    """
    for i in range(1, len(order)):
        if order[i]["artist"] == order[i - 1]["artist"]:
            return False
    return True


def shuffle_with_constraint() -> List[dict]:
    """
    Shuffle songs so that the same artist is not repeated consecutively.
    We:
      - copy the list
      - randomly shuffle
      - check constraint
      - if it fails, try again (up to some attempts)
    This uses:
      - List  (array)
      - random shuffle
      - a simple validity check
    """
    global last_shuffle

    if len(shuffle_songs) <= 1:
        last_shuffle = shuffle_songs[:]
        return last_shuffle

    attempts = 0
    temp = shuffle_songs[:]

    while attempts < 1000:
        random.shuffle(temp)
        if is_valid_order(temp):
            last_shuffle = temp[:]
            return last_shuffle
        attempts += 1

    # If we still fail after many tries (rare unless data is bad,
    # e.g., one artist has almost all songs), we just return original.
    last_shuffle = shuffle_songs[:]
    return last_shuffle


# ---------- API endpoints ----------

@app.get("/shuffle/state")
def get_shuffle_state():
    """
    See current songs list, last shuffled result,
    and artist frequency map (HashMap).
    """
    return {
        "songs": shuffle_songs,
        "shuffled": last_shuffle,
        "artist_counts": artist_counts(),
    }


@app.post("/shuffle/add-song")
def add_shuffle_song(req: ShuffleSongRequest):
    """
    Add a song (title + artist) to the shuffle list.
    """
    song_obj = {"title": req.title, "artist": req.artist}
    shuffle_songs.append(song_obj)
    return get_shuffle_state()


@app.post("/shuffle/run")
def run_shuffle():
    """
    Run the constrained shuffle and return the new order.
    """
    shuffle_with_constraint()
    return get_shuffle_state()

# ============================================
# Problem 3: Playlist Explorer Tree
# Genre -> Subgenre -> Mood -> Artist -> Song
# ============================================

# We'll store the tree as nested dicts:
# {
#   "label": "ROOT",
#   "type": "root",
#   "children": [...]
# }

tree_root = {
    "label": "ROOT",
    "type": "root",
    "children": []
}


class TreeSongRequest(BaseModel):
    title: str
    genre: str
    subgenre: str
    mood: str
    artist: str


def find_child(node: dict, label: str, node_type: str) -> Optional[dict]:
    for child in node.get("children", []):
        if child["label"] == label and child["type"] == node_type:
            return child
    return None


def get_or_create_child(node: dict, label: str, node_type: str) -> dict:
    existing = find_child(node, label, node_type)
    if existing is not None:
        return existing

    new_node = {"label": label, "type": node_type, "children": []}
    node.setdefault("children", []).append(new_node)
    return new_node


def add_song_to_tree(req: TreeSongRequest):
    # ROOT -> Genre -> Subgenre -> Mood -> Artist -> Song
    g = get_or_create_child(tree_root, req.genre, "genre")
    sg = get_or_create_child(g, req.subgenre, "subgenre")
    m = get_or_create_child(sg, req.mood, "mood")
    a = get_or_create_child(m, req.artist, "artist")
    get_or_create_child(a, req.title, "song")  # leaf node


def dfs_traversal() -> List[dict]:
    # Preorder DFS using stack
    result: List[dict] = []
    stack: List[dict] = [tree_root]

    while stack:
        node = stack.pop()
        result.append({"label": node["label"], "type": node["type"]})
        children = node.get("children", [])
        for child in reversed(children):
            stack.append(child)

    return result


def bfs_traversal() -> List[dict]:
    # Level-order BFS using queue
    result: List[dict] = []
    queue = deque([tree_root])

    while queue:
        node = queue.popleft()
        result.append({"label": node["label"], "type": node["type"]})
        for child in node.get("children", []):
            queue.append(child)

    return result


@app.get("/tree/state")
def get_tree_state():
    return {"root": tree_root}


@app.post("/tree/add-song")
def api_tree_add_song(req: TreeSongRequest):
    add_song_to_tree(req)
    return {"root": tree_root}


@app.get("/tree/traverse/{mode}")
def api_tree_traverse(mode: str):
    mode = mode.lower()
    if mode == "dfs":
        order = dfs_traversal()
    elif mode == "bfs":
        order = bfs_traversal()
    else:
        return {"error": "mode must be 'dfs' or 'bfs'"}
    return {"mode": mode, "order": order}

# ============================================
# Problem 4: Smart Recommendations from Play History
# ============================================

# We will:
# - Store songs with simple features: title, genre, duration, bpm
# - Store play history as a list of song IDs
# - Recommend songs NOT played recently but similar to a given song

from typing import Dict

songs_lib: List[dict] = []          # list of {"id", "title", "genre", "duration", "bpm"}
song_title_map: Dict[str, int] = {} # HashMap: title -> id
play_history: List[int] = []        # sequence of song ids (in order of play)
next_song_id: int = 1               # auto-increment id


class RecSongRequest(BaseModel):
    title: str
    genre: str
    duration: int   # in seconds (or any int)
    bpm: int        # beats per minute


class RecPlayRequest(BaseModel):
    title: str      # which song was played


class RecRecommendRequest(BaseModel):
    base_title: str
    window_size: int = 5   # how many last plays to ignore (sliding window)


def find_song_by_title(title: str) -> Optional[dict]:
    song_id = song_title_map.get(title)
    if song_id is None:
        return None
    for s in songs_lib:
        if s["id"] == song_id:
            return s
    return None


def similar_to(base: dict, candidate: dict) -> bool:
    """
    Very simple similarity:
      - same genre
      - bpm within +/- 10
      - duration within +/- 60 seconds
    """
    if base["genre"].lower() != candidate["genre"].lower():
        return False
    if abs(base["bpm"] - candidate["bpm"]) > 10:
        return False
    if abs(base["duration"] - candidate["duration"]) > 60:
        return False
    return True


def get_recent_block(window_size: int) -> set:
    # sliding window of last N played songs
    recent = play_history[-window_size:]
    return set(recent)


@app.get("/rec/state")
def rec_state():
    # basic view of library + history
    return {
        "songs": songs_lib,
        "play_history": play_history,
        "recent_window": play_history[-5:]
    }


@app.post("/rec/add-song")
def rec_add_song(req: RecSongRequest):
    global next_song_id
    # create song
    song = {
        "id": next_song_id,
        "title": req.title,
        "genre": req.genre,
        "duration": req.duration,
        "bpm": req.bpm,
    }
    songs_lib.append(song)
    song_title_map[req.title] = next_song_id
    next_song_id += 1
    return {"message": "Song added", "songs": songs_lib}


@app.post("/rec/play")
def rec_play(req: RecPlayRequest):
    song = find_song_by_title(req.title)
    if song is None:
        return {"error": "Song not found"}
    play_history.append(song["id"])
    return {"message": "Play recorded", "play_history": play_history, "recent_window": play_history[-5:]}


@app.post("/rec/recommend")
def rec_recommend(req: RecRecommendRequest):
    base_song = find_song_by_title(req.base_title)
    if base_song is None:
        return {"error": "Base song not found"}

    recent_set = get_recent_block(req.window_size)

    candidates = []
    for s in songs_lib:
        if s["id"] == base_song["id"]:
            continue
        if s["id"] in recent_set:
            continue
        # similarity check
        if similar_to(base_song, s):
            candidates.append(s)

    return {
        "base_song": base_song,
        "window_size": req.window_size,
        "recommendations": candidates,
        "recent_window_ids": list(recent_set),
    }

