const API = "http://127.0.0.1:8000";

/* ============================
   Problem 1: Undo Playlist
   ============================ */

function updateUndoUI(data) {
  const listHtml = data.songs
    .map((s, i) => `<li>${i}. ${s}</li>`)
    .join("");
  document.getElementById("playlist").innerHTML =
    listHtml || "<li>[Empty]</li>";

  const logsHtml = data.logs
    .map((l) => `<li>${l}</li>`)
    .join("");
  document.getElementById("logs").innerHTML =
    logsHtml || "<li>No actions yet.</li>";
}

async function fetchUndoState() {
  const res = await fetch(`${API}/state`);
  const data = await res.json();
  updateUndoUI(data);
}

async function addSong() {
  const song = document.getElementById("song").value;
  const posVal = document.getElementById("pos").value;
  const position = posVal === "" ? null : Number(posVal);

  const res = await fetch(`${API}/add`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ song, position }),
  });
  const data = await res.json();
  updateUndoUI(data);
}

async function removeSong() {
  const index = Number(document.getElementById("del").value);

  const res = await fetch(`${API}/remove`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ index }),
  });
  const data = await res.json();
  updateUndoUI(data);
}

async function moveSong() {
  const from = Number(document.getElementById("from").value);
  const to = Number(document.getElementById("to").value);

  const res = await fetch(`${API}/move`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ from_index: from, to_index: to }),
  });
  const data = await res.json();
  updateUndoUI(data);
}

async function undoAction() {
  const n = Number(document.getElementById("undo").value || "1");

  const res = await fetch(`${API}/undo`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ n }),
  });
  const data = await res.json();
  updateUndoUI(data);
}

/* ============================
   Problem 2: Shuffle with Constraints
   ============================ */

function updateShuffleUI(data) {
  const songsHtml = data.songs
    .map((s, i) => `<li>${i}. ${s.title} – ${s.artist}</li>`)
    .join("");
  document.getElementById("shuffleSongs").innerHTML =
    songsHtml || "<li>[No songs added yet]</li>";

  const shuffledHtml = data.shuffled
    .map((s, i) => `<li>${i}. ${s.title} – ${s.artist}</li>`)
    .join("");
  document.getElementById("shuffleResult").innerHTML =
    shuffledHtml || "<li>[Not shuffled yet]</li>";

  const counts = data.artist_counts || {};
  const countsHtml = Object.keys(counts)
    .map((artist) => `<li>${artist}: ${counts[artist]}</li>`)
    .join("");
  document.getElementById("artistCounts").innerHTML =
    countsHtml || "<li>No artists yet.</li>";
}

async function fetchShuffleState() {
  const res = await fetch(`${API}/shuffle/state`);
  const data = await res.json();
  updateShuffleUI(data);
}

async function addShuffleSong() {
  const title = document.getElementById("shuffleTitle").value;
  const artist = document.getElementById("shuffleArtist").value;

  const res = await fetch(`${API}/shuffle/add-song`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, artist }),
  });
  const data = await res.json();
  updateShuffleUI(data);

  document.getElementById("shuffleTitle").value = "";
  document.getElementById("shuffleArtist").value = "";
}

async function runShuffle() {
  const res = await fetch(`${API}/shuffle/run`, {
    method: "POST",
  });
  const data = await res.json();
  updateShuffleUI(data);
}

/* ============================
   Problem 3: Playlist Explorer Tree
   ============================ */

function renderTreeNode(node) {
  let html = `<li>${node.type.toUpperCase()}: ${node.label}`;
  if (node.children && node.children.length > 0) {
    html += "<ul>";
    node.children.forEach((child) => {
      html += renderTreeNode(child);
    });
    html += "</ul>";
  }
  html += "</li>";
  return html;
}

function updateTreeUI(rootData) {
  const root = rootData.root;
  if (!root) {
    document.getElementById("treeRoot").innerHTML = "<p>No tree yet.</p>";
    return;
  }
  const html = `<ul>${renderTreeNode(root)}</ul>`;
  document.getElementById("treeRoot").innerHTML = html;
}

async function fetchTreeState() {
  const res = await fetch(`${API}/tree/state`);
  const data = await res.json();
  updateTreeUI(data);
}

async function addTreeSong() {
  const title = document.getElementById("treeTitle").value;
  const genre = document.getElementById("treeGenre").value;
  const subgenre = document.getElementById("treeSubgenre").value;
  const mood = document.getElementById("treeMood").value;
  const artist = document.getElementById("treeArtist").value;

  const res = await fetch(`${API}/tree/add-song`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, genre, subgenre, mood, artist }),
  });
  const data = await res.json();
  updateTreeUI(data);

  document.getElementById("treeTitle").value = "";
  document.getElementById("treeGenre").value = "";
  document.getElementById("treeSubgenre").value = "";
  document.getElementById("treeMood").value = "";
  document.getElementById("treeArtist").value = "";
}

async function runTreeTraversal(mode) {
  const res = await fetch(`${API}/tree/traverse/${mode}`);
  const data = await res.json();

  if (data.error) {
    document.getElementById("treeTraversal").innerHTML =
      `<li>${data.error}</li>`;
    return;
  }

  const html = data.order
    .map(
      (n, i) =>
        `<li>${i}. [${n.type.toUpperCase()}] ${n.label}</li>`
    )
    .join("");

  document.getElementById("treeTraversal").innerHTML =
    html || "<li>No nodes yet.</li>";
}

/* ============================
   Problem 4: Smart Recommendations
   ============================ */

function updateRecUI(data) {
  // songs
  const songsHtml = (data.songs || [])
    .map(
      (s, i) =>
        `<li>${i}. ${s.title} (${s.genre}, ${s.duration}s, ${s.bpm} BPM)</li>`
    )
    .join("");
  document.getElementById("recSongs").innerHTML =
    songsHtml || "<li>No songs in library.</li>";

  // recent window
  const recent = data.recent_window || [];
  const historyHtml = recent
    .map((id, i) => `<li>${i}. Song ID: ${id}</li>`)
    .join("");
  document.getElementById("recHistory").innerHTML =
    historyHtml || "<li>No plays yet.</li>";
}

async function fetchRecState() {
  const res = await fetch(`${API}/rec/state`);
  const data = await res.json();
  updateRecUI(data);
}

async function addRecSong() {
  const title = document.getElementById("recTitle").value;
  const genre = document.getElementById("recGenre").value;
  const duration = Number(document.getElementById("recDuration").value);
  const bpm = Number(document.getElementById("recBpm").value);

  const res = await fetch(`${API}/rec/add-song`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, genre, duration, bpm }),
  });
  const data = await res.json();
  // state doesn't include recent_window here, so just refetch:
  await fetchRecState();

  document.getElementById("recTitle").value = "";
  document.getElementById("recGenre").value = "";
  document.getElementById("recDuration").value = "";
  document.getElementById("recBpm").value = "";
}

async function playSong() {
  const title = document.getElementById("playTitle").value;

  const res = await fetch(`${API}/rec/play`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });
  const data = await res.json();
  await fetchRecState(); // refresh recent window
  document.getElementById("playTitle").value = "";
}

async function getRecommendations() {
  const baseTitle = document.getElementById("baseTitle").value;
  const windowSizeStr = document.getElementById("windowSize").value || "5";
  const windowSize = Number(windowSizeStr);

  const res = await fetch(`${API}/rec/recommend`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ base_title: baseTitle, window_size: windowSize }),
  });
  const data = await res.json();

  if (data.error) {
    document.getElementById("recResults").innerHTML =
      `<li>${data.error}</li>`;
    return;
  }

  const recs = data.recommendations || [];
  const html = recs
    .map(
      (s, i) =>
        `<li>${i}. ${s.title} (${s.genre}, ${s.duration}s, ${s.bpm} BPM)</li>`
    )
    .join("");
  document.getElementById("recResults").innerHTML =
    html || "<li>No suitable recommendations found.</li>";
}

/* ============================
   Initial load
   ============================ */

fetchUndoState();
fetchShuffleState();
fetchTreeState();
fetchRecState();
