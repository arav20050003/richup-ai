/* ═══════════════════════════════════════════════════════
   RICHUP AI — game.js   (WebSocket multiplayer edition)
   ═══════════════════════════════════════════════════════ */
'use strict';

// Resolve player session BEFORE any other state is declared.
// undefined = user hasn't chosen yet → show join overlay
// null      = watching as spectator  → hide overlay, no controls
// string    = joined as player name  → hide overlay, full controls
const _savedPlayer = localStorage.getItem('richup_player');
const _initialName =
  _savedPlayer === '__spectator__' ? null :
  _savedPlayer                     ? _savedPlayer :
  undefined;

// ─── Board data ───────────────────────────────────────────────────
const SPACES = [
  {p:0,  t:'start',    n:'Start',          i:'🏁'},
  {p:1,  t:'property', n:'Salvador',       i:'🇧🇷', g:'Brazil',  pr:120, r:60},
  {p:2,  t:'treasure', n:'Treasure',       i:'💎'},
  {p:3,  t:'property', n:'Rio',            i:'🇧🇷', g:'Brazil',  pr:120, r:60},
  {p:4,  t:'tax',      n:'Earnings Tax',   i:'💸',  amt:'10%'},
  {p:5,  t:'airport',  n:'TLV Airport',    i:'✈️',  pr:200, r:50},
  {p:6,  t:'property', n:'Tel Aviv',       i:'🇮🇱', g:'Israel',  pr:200, r:100},
  {p:7,  t:'surprise', n:'Surprise',       i:'❓'},
  {p:8,  t:'property', n:'Haifa',          i:'🇮🇱', g:'Israel',  pr:200, r:100},
  {p:9,  t:'property', n:'Jerusalem',      i:'🇮🇱', g:'Israel',  pr:240, r:120},
  {p:10, t:'prison',   n:'Prison',         i:'🔒'},
  {p:11, t:'property', n:'Venice',         i:'🇮🇹', g:'Italy',   pr:280, r:140},
  {p:12, t:'utility',  n:'Electric Co.',   i:'⚡',  pr:150},
  {p:13, t:'property', n:'Milan',          i:'🇮🇹', g:'Italy',   pr:280, r:140},
  {p:14, t:'property', n:'Rome',           i:'🇮🇹', g:'Italy',   pr:320, r:160},
  {p:15, t:'airport',  n:'MUC Airport',    i:'✈️',  pr:200, r:50},
  {p:16, t:'property', n:'Frankfurt',      i:'🇩🇪', g:'Germany', pr:360, r:180},
  {p:17, t:'treasure', n:'Treasure',       i:'💎'},
  {p:18, t:'property', n:'Munich',         i:'🇩🇪', g:'Germany', pr:360, r:180},
  {p:19, t:'property', n:'Berlin',         i:'🇩🇪', g:'Germany', pr:400, r:200},
  {p:20, t:'vacation', n:'Vacation',       i:'🌴'},
  {p:21, t:'property', n:'Shenzhen',       i:'🇨🇳', g:'China',   pr:440, r:220},
  {p:22, t:'surprise', n:'Surprise',       i:'❓'},
  {p:23, t:'property', n:'Beijing',        i:'🇨🇳', g:'China',   pr:440, r:220},
  {p:24, t:'property', n:'Shanghai',       i:'🇨🇳', g:'China',   pr:480, r:240},
  {p:25, t:'airport',  n:'CDG Airport',    i:'✈️',  pr:200, r:50},
  {p:26, t:'property', n:'Lyon',           i:'🇫🇷', g:'France',  pr:520, r:260},
  {p:27, t:'property', n:'Toulouse',       i:'🇫🇷', g:'France',  pr:520, r:260},
  {p:28, t:'utility',  n:'Water Co.',      i:'🚰',  pr:150},
  {p:29, t:'property', n:'Paris',          i:'🇫🇷', g:'France',  pr:560, r:280},
  {p:30, t:'go_prison',n:'Go to Prison',   i:'☠️'},
  {p:31, t:'property', n:'Liverpool',      i:'🇬🇧', g:'UK',      pr:600, r:300},
  {p:32, t:'property', n:'Manchester',     i:'🇬🇧', g:'UK',      pr:600, r:300},
  {p:33, t:'treasure', n:'Treasure',       i:'💎'},
  {p:34, t:'property', n:'London',         i:'🇬🇧', g:'UK',      pr:640, r:320},
  {p:35, t:'airport',  n:'JFK Airport',    i:'✈️',  pr:200, r:50},
  {p:36, t:'surprise', n:'Surprise',       i:'❓'},
  {p:37, t:'property', n:'San Francisco',  i:'🇺🇸', g:'USA',     pr:700, r:350},
  {p:38, t:'tax',      n:'Premium Tax',    i:'🔄',  amt:75},
  {p:39, t:'property', n:'New York',       i:'🇺🇸', g:'USA',     pr:800, r:400},
];

// Grid positions: row/col (1-indexed) and orientation for each board position
const GRID_POS = (() => {
  const m = {};
  for (let i = 0; i <= 10; i++) m[i] = {row:11, col:i+1, ori: (i===0||i===10)?'corner':'bottom'};
  for (let i = 11; i <= 19; i++) m[i] = {row:11-(i-10), col:11, ori:'right'};
  for (let i = 20; i <= 30; i++) m[i] = {row:1, col:11-(i-20), ori: (i===20||i===30)?'corner':'top'};
  for (let i = 31; i <= 39; i++) m[i] = {row:i-29, col:1, ori:'left'};
  return m;
})();

const GRP_COLOR = {
  Brazil:'#4caf50', Israel:'#7986cb', Italy:'#e53935', Germany:'#555555',
  China:'#e53935',  France:'#1e88e5', UK:'#8e24aa',    USA:'#f4511e',
};
const GRP_BG = {
  Brazil:'rgba(76,175,80,.18)',   Israel:'rgba(121,134,203,.18)',
  Italy:'rgba(229,57,53,.18)',    Germany:'rgba(80,80,80,.28)',
  China:'rgba(229,57,53,.18)',    France:'rgba(30,136,229,.18)',
  UK:'rgba(142,36,170,.18)',      USA:'rgba(244,81,30,.18)',
};
const DICE_DOTS = {
  1:[[1,1]], 2:[[0,0],[2,2]], 3:[[0,0],[1,1],[2,2]],
  4:[[0,0],[0,2],[2,0],[2,2]], 5:[[0,0],[0,2],[1,1],[2,0],[2,2]],
  6:[[0,0],[0,2],[1,0],[1,2],[2,0],[2,2]],
};

// ─── Runtime state ────────────────────────────────────────────────
let G         = null;
let myName    = _initialName;   // undefined | null | string
let myToken   = null;
let ws        = null;
let autoTimer = null;
let aiSpeed   = 900;
let busy      = false;
let spaceEls  = {};   // pos → DOM element
let tokenEls  = {};   // playerName → DOM element

// ─── Boot ─────────────────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', () => {
  myToken = localStorage.getItem('richup_token') || crypto.randomUUID();
  localStorage.setItem('richup_token', myToken);
  // Note: myName is already resolved from localStorage at file load time

  buildBoardDOM();
  resizeBoard();
  window.addEventListener('resize', () => { resizeBoard(); if (G) renderTokens(G.players); });

  document.getElementById('room-url').value = window.location.href;
  connectWS();
});

// ─── WebSocket ────────────────────────────────────────────────────
function connectWS() {
  const proto = location.protocol === 'https:' ? 'wss' : 'ws';
  ws = new WebSocket(`${proto}://${location.host}/ws`);

  ws.onopen    = () => console.log('[WS] connected');
  ws.onmessage = (evt) => {
    const state = JSON.parse(evt.data);
    if (state.phase === 'no_game') { G = null; maybeShowJoinOverlay([]); return; }
    G = state;
    renderAll();
    // Check if it's my turn and I need to show buy modal
    if (G.current_player === myName &&
        G.current_player_action === 'buy_decision' &&
        G.pending_buy_pos != null) {
      showBuyModal(G.pending_buy_pos);
    }
    // AI auto-turn
    if (document.getElementById('ai-auto')?.checked) {
      const curP = G.players[G.current_player_idx];
      if (curP && !(G.human_players||[]).includes(curP.name) &&
          G.phase === 'playing' && !G.game_over) {
        scheduleAiTurn();
      }
    }
  };
  ws.onclose = () => { console.log('[WS] closed — reconnecting'); setTimeout(connectWS, 2000); };
  ws.onerror = (e) => console.error('[WS]', e);
}

// ─── Build board DOM ──────────────────────────────────────────────
function buildBoardDOM() {
  const grid = document.getElementById('board-grid');
  document.querySelectorAll('.board-space').forEach(e => e.remove());

  SPACES.forEach(sp => {
    const gp  = GRID_POS[sp.p];
    const ori = gp.ori;
    const el  = document.createElement('div');
    el.className =
      `board-space stype-${sp.t}` +
      (ori === 'corner' ? ' space-corner' : '') +
      (ori === 'bottom' ? ' bottom-row'   : '') +
      (ori === 'top'    ? ' top-row'      : '') +
      (ori === 'right'  ? ' right-col'    : '') +
      (ori === 'left'   ? ' left-col'     : '');
    el.style.gridRow    = gp.row;
    el.style.gridColumn = gp.col;
    el.dataset.pos = sp.p;
    if (sp.g) el.style.background = GRP_BG[sp.g] || '';
    el.innerHTML = buildSpaceHTML(sp);
    el.addEventListener('mouseenter', e => showTip(e, sp.p));
    el.addEventListener('mousemove',  e => moveTip(e));
    el.addEventListener('mouseleave', hideTip);
    grid.appendChild(el);
    spaceEls[sp.p] = el;
  });
}

function buildSpaceHTML(sp) {
  const color = sp.g ? GRP_COLOR[sp.g] : null;
  const priceStr = sp.pr ? `${sp.pr} $` :
                   sp.amt !== undefined ? (typeof sp.amt === 'string' ? sp.amt : `${sp.amt} $`) : '';
  let h = '';
  if (color) h += `<div class="space-bar" style="--bar-color:${color}"></div>`;
  h += `<div class="space-oborder" id="ob-${sp.p}"></div>`;
  if (sp.t === 'prison') h += '<div class="prison-stripes"></div>';
  h += `<div class="space-inner">`;
  h += `<div class="space-icon">${sp.i}</div>`;
  h += `<div class="space-name">${sp.n}</div>`;
  if (priceStr) h += `<div class="space-price">${priceStr}</div>`;
  h += `<div class="space-houses" id="sh-${sp.p}"></div>`;
  h += `</div>`;
  return h;
}

// ─── Fluid board sizing ───────────────────────────────────────────
function resizeBoard() {
  const area   = document.getElementById('board-area');
  const rect   = area.getBoundingClientRect();
  const size   = Math.floor(Math.min(rect.width - 8, rect.height - 8));
  const wrap   = document.getElementById('board-wrapper');
  wrap.style.width  = size + 'px';
  wrap.style.height = size + 'px';
  // Scale dice to ~7% of board size
  const dieSize = Math.max(32, Math.round(size * 0.07));
  document.querySelectorAll('.die').forEach(d => {
    d.style.width  = dieSize + 'px';
    d.style.height = dieSize + 'px';
  });
}

// ─── Render all ───────────────────────────────────────────────────
function renderAll() {
  if (!G) return;
  updateButtons();
  renderBoard(G.board);
  renderTokens(G.players);
  renderCenterEvents(G.events || []);
  renderPlayerPanel(G);
  renderDice(G.dice || [1, 1]);
  renderChatMessages(G.chat_messages || []);
  maybeShowJoinOverlay(G.human_players || []);
  if (G.game_over) showGameOver(G);
}

// ─── Button / UI state ────────────────────────────────────────────
function updateButtons() {
  if (!G) return;
  const phase     = G.phase;
  const action    = G.current_player_action;
  const curP      = G.current_player;
  const isMyTurn  = typeof myName === 'string' && myName === curP;
  const isSpect   = myName === null || myName === undefined;

  const startBtn  = document.getElementById('start-game-btn');
  const rollBtn   = document.getElementById('roll-btn');
  const endBtn    = document.getElementById('end-turn-btn');
  const watchMsg  = document.getElementById('watching-msg');
  const settPanel = document.getElementById('settings-panel');
  const gamePanel = document.getElementById('game-panel');

  settPanel.classList.toggle('hidden', phase !== 'lobby');
  gamePanel.classList.toggle('hidden', phase === 'lobby');
  if (phase !== 'lobby') document.getElementById('view-room-btn').classList.remove('hidden');

  startBtn.style.display = phase === 'lobby' ? 'block' : 'none';
  rollBtn.style.display  = 'none';
  endBtn.style.display   = 'none';
  watchMsg.style.display = 'none';

  if (phase === 'playing') {
    if (isSpect || !isMyTurn) {
      watchMsg.style.display = 'block';
      watchMsg.textContent   = isSpect ? '👁 Spectating…' : `⏳ ${curP}'s turn…`;
    } else {
      // It's my turn
      if (action === 'roll')     rollBtn.style.display = 'block';
      if (action === 'end_turn') endBtn.style.display  = 'block';
      // buy_decision → modal open, neither button shown
    }
  }

  rollBtn.disabled = busy;
  endBtn.disabled  = busy;

  // Topbar pill
  const pill = document.getElementById('my-player-pill');
  if (typeof myName === 'string' && G.players) {
    const me = G.players.find(p => p.name === myName);
    if (me) {
      pill.classList.remove('hidden');
      const av = document.getElementById('pill-avatar');
      av.textContent        = me.avatar || me.name[0];
      av.style.background   = me.color;
      document.getElementById('pill-name').textContent = me.name;
    }
  } else {
    pill.classList.add('hidden');
  }
}

// ─── Board render ─────────────────────────────────────────────────
function renderBoard(board) {
  if (!board) return;
  board.forEach(sp => {
    const el = spaceEls[sp.pos];
    if (!el) return;
    const ob = document.getElementById(`ob-${sp.pos}`);
    if (ob) ob.style.border = sp.owner_color
      ? `3px solid ${sp.owner_color}` : '3px solid transparent';
    const sh = document.getElementById(`sh-${sp.pos}`);
    if (sh) {
      sh.innerHTML = '';
      if (sp.hotel) sh.innerHTML = '<span class="house-pip">🏨</span>';
      else for (let i = 0; i < (sp.houses || 0); i++) sh.innerHTML += '<span class="house-pip">🏠</span>';
    }
    el.style.opacity = sp.mortgaged ? '0.45' : '';
  });
}

// ─── Token render ─────────────────────────────────────────────────
function renderTokens(players) {
  const layer = document.getElementById('token-layer');
  if (!layer || !players) return;
  const lr    = layer.getBoundingClientRect();
  const tokW  = Math.max(18, Math.min(28, Math.round(layer.offsetWidth * 0.033)));
  const byPos = {};
  players.forEach(p => { if (!p.is_bankrupt) (byPos[p.position] = byPos[p.position] || []).push(p); });

  players.forEach(p => {
    if (!tokenEls[p.name]) {
      const t = document.createElement('div');
      t.className = 'player-token';
      t.title = `${p.name} (${p.model_id})`;
      layer.appendChild(t);
      tokenEls[p.name] = t;
    }
    const tok = tokenEls[p.name];
    tok.style.cssText += `width:${tokW}px;height:${tokW}px;font-size:${Math.round(tokW*.5)}px;background:${p.color};`;
    tok.textContent = p.avatar || p.name[0];
    tok.classList.toggle('active-player', p.name === G?.current_player);
    tok.classList.toggle('bankrupt',      p.is_bankrupt);
    if (p.is_bankrupt) { tok.style.opacity = '0.2'; return; }
    tok.style.opacity = '';

    const spEl = spaceEls[p.position];
    if (!spEl) return;
    const sr     = spEl.getBoundingClientRect();
    const bucket = byPos[p.position] || [p];
    const idx    = bucket.findIndex(b => b.name === p.name);
    const count  = bucket.length;
    const gap    = 3;
    const cx     = sr.left - lr.left + sr.width  / 2;
    const cy     = sr.top  - lr.top  + sr.height / 2;
    const totalW = count * tokW + (count - 1) * gap;
    tok.style.left = `${cx - totalW / 2 + idx * (tokW + gap)}px`;
    tok.style.top  = `${cy - tokW / 2}px`;
  });
}

// ─── Dice ──────────────────────────────────────────────────────────
function renderDice(dice) {
  renderDieFace('die-0', dice[0] || 1);
  renderDieFace('die-1', dice[1] || 1);
}
function renderDieFace(id, val) {
  const el = document.getElementById(id);
  if (!el) return;
  const v    = Math.max(1, Math.min(6, val));
  const dots = DICE_DOTS[v] || DICE_DOTS[1];
  const grid = Array.from({length:3}, () => Array(3).fill(false));
  dots.forEach(([r, c]) => { grid[r][c] = true; });
  el.innerHTML = '';
  for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) {
    const d = document.createElement('div');
    d.className      = 'dot';
    d.style.background = grid[r][c] ? '#1a1625' : 'transparent';
    el.appendChild(d);
  }
}
function animateDice() {
  ['die-0','die-1'].forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    el.classList.remove('rolling'); void el.offsetWidth; el.classList.add('rolling');
  });
}

// ─── Center events ────────────────────────────────────────────────
function renderCenterEvents(evts) {
  const el = document.getElementById('center-events');
  if (!el) return;
  el.innerHTML = evts.slice(-3).map(e =>
    `<div style="margin-bottom:2px">${e}</div>`).join('');
}

// ─── Player panel ─────────────────────────────────────────────────
function renderPlayerPanel(state) {
  if (state.phase === 'lobby') return;
  const humans = state.human_players || [];

  const pl = document.getElementById('player-list');
  if (pl) {
    pl.innerHTML = state.players.map(p => {
      const isActive = p.name === state.current_player;
      const isMe     = p.name === myName;
      const isHuman  = humans.includes(p.name);
      const props    = (p.properties || []).map(pos => {
        const sp  = SPACES[pos];
        const col = sp?.g ? GRP_COLOR[sp.g] : '#666';
        return `<span class="prop-pip" style="background:${col}" title="${sp?.n || ''}"></span>`;
      }).join('');
      return `
        <div class="player-row${isActive?' active':''}${isMe?' is-me':''}${p.is_bankrupt?' bankrupt':''}">
          <div class="pl-avatar" style="background:${p.color}">${p.avatar || p.name[0]}</div>
          <div class="pl-info">
            <div class="pl-name">
              ${p.name}${p.is_host ? ' 👑' : ''}${p.in_prison ? ' 🔒' : ''}${p.is_bankrupt ? ' 💀' : ''}
              ${isMe ? '<span style="font-size:9px;color:var(--accent-h)"> (you)</span>' : ''}
            </div>
            <div class="pl-model">${p.model_id}</div>
            <div class="pl-props">${props}</div>
          </div>
          <div style="display:flex;flex-direction:column;align-items:flex-end;gap:3px">
            <div class="pl-cash">$${(p.cash || 0).toLocaleString()}</div>
            <div class="${isHuman ? 'human-dot' : 'ai-dot'}" title="${isHuman ? 'Human' : 'AI bot'}"></div>
          </div>
        </div>`;
    }).join('');
  }

  // My properties — show for my player, else show player[0]'s
  const me = state.players.find(p => p.name === myName) || state.players[0];
  if (me) {
    const cnt = document.getElementById('my-prop-count');
    if (cnt) cnt.textContent = (me.properties || []).length;
    const list = document.getElementById('my-props');
    if (list) {
      if (!(me.properties || []).length) {
        list.innerHTML = '<span style="font-size:10px;color:var(--text-dim)">No properties yet</span>';
      } else {
        list.innerHTML = me.properties.map(pos => {
          const sp  = SPACES[pos];
          const col = sp?.g ? GRP_COLOR[sp.g] : '#555';
          return `<span class="prop-chip" style="background:${col}">${sp?.i || '🏠'} ${sp?.n || ''}</span>`;
        }).join('');
      }
    }
  }

  renderTrades(state.pending_trades || []);
}

function renderTrades(trades) {
  const el = document.getElementById('trades-list');
  if (!el) return;
  const pending = trades.filter(t => t.status === 'pending');
  if (!pending.length) { el.innerHTML = '<div class="trades-empty">No active trades</div>'; return; }
  el.innerHTML = pending.map(t => `
    <div class="trade-mini">
      <div style="font-weight:600;font-size:11px">${t.from} → ${t.to}</div>
      <div style="color:var(--text-dim);font-size:10px">
        Offers $${t.offer_cash}${t.offer_props.length ? ' + ' + t.offer_props.length + ' props' : ''}
      </div>
      <div class="trade-mini-btns">
        <button class="t-acc" onclick="respondTrade('${t.id}','accept')">Accept</button>
        <button class="t-rej" onclick="respondTrade('${t.id}','reject')">Reject</button>
      </div>
    </div>`).join('');
}

// ─── Join overlay ─────────────────────────────────────────────────
function maybeShowJoinOverlay(humanPlayers) {
  const overlay = document.getElementById('join-overlay');
  // Only show if user hasn't decided yet (myName === undefined)
  if (myName !== undefined) { overlay.classList.add('hidden'); return; }
  overlay.classList.remove('hidden');

  const grid    = document.getElementById('join-grid');
  const players = G?.players || [
    {name:'Llama',    model_id:'llama3',      color:'#ff5722', avatar:'🦙'},
    {name:'DeepSeek', model_id:'deepseek-r1', color:'#2196f3', avatar:'🤖'},
    {name:'Qwen',     model_id:'qwen2.5',     color:'#4caf50', avatar:'🐉'},
    {name:'Mistral',  model_id:'mistral-7b',  color:'#9c27b0', avatar:'🌪️'},
  ];
  grid.innerHTML = players.map(p => {
    const taken = humanPlayers.includes(p.name);
    return `
      <button class="join-player-btn${taken ? ' taken' : ''}"
              ${taken ? 'disabled' : ''}
              onclick="joinAs('${p.name}')">
        <div class="jpb-emoji">${p.avatar || p.name[0]}</div>
        <div class="jpb-name">${p.name}</div>
        <div class="jpb-model">${p.model_id}</div>
        <div style="width:8px;height:8px;border-radius:50%;background:${p.color};margin-top:2px"></div>
      </button>`;
  }).join('');
}

async function joinAs(playerName) {
  myName = playerName;
  localStorage.setItem('richup_player', myName);
  document.getElementById('join-overlay').classList.add('hidden');
  try {
    await api('POST', '/api/join', {player_name: myName, token: myToken});
    showToast(`✅ Playing as ${myName}`, 'join');
    updateButtons();
  } catch(e) {
    showToast(e.message || 'Could not join', 'default');
    myName = undefined;
    localStorage.removeItem('richup_player');
    document.getElementById('join-overlay').classList.remove('hidden');
  }
}

function joinAsSpectator() {
  myName = null;
  localStorage.setItem('richup_player', '__spectator__');
  document.getElementById('join-overlay').classList.add('hidden');
  updateButtons();
  showToast('👁 Watching as spectator', 'default');
}

async function leaveGame() {
  if (!myName) return;
  try { await api('POST', '/api/leave', {player_name: myName, token: myToken}); } catch(e) {}
  myName = undefined;
  localStorage.removeItem('richup_player');
  document.getElementById('my-player-pill').classList.add('hidden');
  updateButtons();
  showToast('Left player slot', 'default');
  // Re-show join overlay
  if (G) maybeShowJoinOverlay(G.human_players || []);
}

// ─── Game actions ─────────────────────────────────────────────────
async function startGame() {
  if (busy) return;
  busy = true;
  try { await api('POST', '/api/start-game'); }
  catch(e) { showToast(e.message, 'default'); }
  finally { busy = false; }
}

async function doRoll() {
  if (busy) return;
  if (G?.current_player !== myName) return;
  busy = true;
  document.getElementById('roll-btn').disabled = true;
  try {
    animateDice();
    await sleep(350);
    await api('POST', '/api/roll-dice', {player_name: myName, token: myToken});
    // WS push handles state update
  } catch(e) { showToast(e.message || 'Roll failed', 'default'); }
  finally { busy = false; document.getElementById('roll-btn').disabled = false; }
}

async function doBuy() {
  if (busy) return;
  busy = true;
  closeBuyModal();
  try { await api('POST', '/api/buy-property', {player_name: myName, token: myToken}); }
  catch(e) { showToast(e.message, 'default'); }
  finally { busy = false; }
}

async function doPass() {
  if (busy) return;
  busy = true;
  closeBuyModal();
  try { await api('POST', '/api/pass-property', {player_name: myName, token: myToken}); }
  catch(e) { showToast(e.message, 'default'); }
  finally { busy = false; }
}

async function doEndTurn() {
  if (busy) return;
  busy = true;
  try { await api('POST', '/api/end-turn', {player_name: myName || '', token: myToken}); }
  catch(e) { showToast(e.message, 'default'); }
  finally { busy = false; }
}

// ─── AI auto-play ─────────────────────────────────────────────────
function toggleAuto(on) {
  clearTimeout(autoTimer);
  autoTimer = null;
  if (on && G?.phase === 'playing') scheduleAiTurn();
}
function scheduleAiTurn() {
  clearTimeout(autoTimer);
  if (!document.getElementById('ai-auto')?.checked) return;
  autoTimer = setTimeout(runAiTurn, aiSpeed);
}
async function runAiTurn() {
  if (!G || G.phase !== 'playing' || G.game_over) return;
  const humans = G.human_players || [];
  const curP   = G.players[G.current_player_idx];
  if (!curP || humans.includes(curP.name)) return;

  const action = G.current_player_action;
  try {
    if (action === 'roll') {
      animateDice();
      await sleep(350);
      await api('POST', '/api/roll-dice', {player_name: curP.name, token: ''});
    } else if (action === 'buy_decision') {
      const pos   = G.pending_buy_pos;
      const bsp   = G.board?.[pos];
      const price = bsp?.price || 0;
      const grpSp = (G.board || []).filter(s => s.group === bsp?.group);
      const owned = grpSp.filter(s => s.owner === curP.name).length;
      const shouldBuy = curP.cash > price + 300 ||
        (owned === grpSp.length - 1 && curP.cash >= price);
      if (shouldBuy) await api('POST', '/api/buy-property',  {player_name: curP.name, token: ''});
      else           await api('POST', '/api/pass-property', {player_name: curP.name, token: ''});
    } else if (action === 'end_turn') {
      await api('POST', '/api/end-turn', {player_name: curP.name, token: ''});
    }
  } catch(e) { console.warn('AI action failed:', e.message); }
  scheduleAiTurn();
}
function setAiSpeed(val) {
  aiSpeed = parseInt(val);
  document.getElementById('ai-speed-label').textContent = val + 'ms';
}

// ─── Buy modal ────────────────────────────────────────────────────
function showBuyModal(pos) {
  const sp  = SPACES[pos];
  if (!sp) return;
  const player = G?.players?.find(p => p.name === G.current_player);
  document.getElementById('m-flag').textContent  = sp.i || '🏠';
  document.getElementById('m-city').textContent  = sp.n;
  document.getElementById('m-price').textContent = `$${sp.pr || 0}`;
  document.getElementById('m-rent').textContent  = `$${sp.r || sp.pr || 0}`;
  document.getElementById('m-group').textContent = sp.g || '—';
  const btn = document.getElementById('m-buy-btn');
  btn.textContent = `Buy $${sp.pr || 0}`;
  btn.disabled    = player ? player.cash < (sp.pr || 0) : true;
  document.getElementById('buy-modal').classList.remove('hidden');
}
function closeBuyModal() { document.getElementById('buy-modal').classList.add('hidden'); }

// ─── Trade modal ──────────────────────────────────────────────────
function openTradeModal() {
  if (!G || G.phase !== 'playing' || !myName) return;
  const others = G.players.filter(p => p.name !== myName && !p.is_bankrupt);
  if (!others.length) { showToast('No other players to trade with', 'default'); return; }
  const sel = document.getElementById('trade-with-sel');
  sel.innerHTML = others.map(p => `<option value="${p.name}">${p.name}</option>`).join('');
  refreshTradeWith();
  document.getElementById('trade-modal').classList.remove('hidden');
}
function refreshTradeWith() {
  const theirName = document.getElementById('trade-with-sel').value;
  const me   = G?.players.find(p => p.name === myName);
  const them = G?.players.find(p => p.name === theirName);
  const fill = (grid, props) => {
    grid.innerHTML = (props || []).map(pos => {
      const sp  = SPACES[pos];
      const col = sp?.g ? GRP_COLOR[sp.g] : '#555';
      return `<div class="trade-prop" style="background:${col}" data-pos="${pos}"
               onclick="this.classList.toggle('sel')">${sp?.i || ''} ${sp?.n || ''}</div>`;
    }).join('') || '<span style="font-size:10px;color:var(--text-dim)">None</span>';
  };
  fill(document.getElementById('t-offer-props'), me?.properties);
  fill(document.getElementById('t-want-props'),  them?.properties);
}
function closeTradeModal() { document.getElementById('trade-modal').classList.add('hidden'); }
async function sendTrade() {
  const to = document.getElementById('trade-with-sel').value;
  const oc = parseInt(document.getElementById('t-offer-cash').value) || 0;
  const wc = parseInt(document.getElementById('t-want-cash').value)  || 0;
  const op = [...document.querySelectorAll('#t-offer-props .sel')].map(e => +e.dataset.pos);
  const wp = [...document.querySelectorAll('#t-want-props  .sel')].map(e => +e.dataset.pos);
  closeTradeModal();
  try {
    await api('POST', '/api/create-trade', {
      from_player: myName, to_player: to,
      offer_cash: oc, offer_props: op, want_cash: wc, want_props: wp,
    });
    showToast(`💱 Trade offer sent to ${to}`, 'default');
  } catch(e) { showToast(e.message, 'default'); }
}
async function respondTrade(id, resp) {
  try { await api('POST', '/api/respond-trade', {trade_id: id, response: resp}); }
  catch(e) { showToast(e.message, 'default'); }
}

// ─── Reset / new game ─────────────────────────────────────────────
async function resetGame() {
  clearTimeout(autoTimer);
  document.getElementById('gameover-overlay').classList.add('hidden');
  document.getElementById('ai-auto').checked = false;
  Object.values(tokenEls).forEach(t => t.remove()); tokenEls = {};
  myName = undefined;
  localStorage.removeItem('richup_player');
  try {
    await api('POST', '/api/reset');
    await api('POST', '/api/new-game');
    // WS will push the new state
  } catch(e) { showToast('Reset failed', 'default'); }
}

// ─── Chat ─────────────────────────────────────────────────────────
function renderChatMessages(msgs) {
  const el = document.getElementById('chat-messages');
  if (!msgs.length) { el.innerHTML = '<div class="chat-empty">No messages yet</div>'; return; }
  el.innerHTML = msgs.map(m => {
    const p   = G?.players.find(p => p.name === m.player);
    const col = p?.color || '#aaa';
    return `<div class="chat-msg"><span class="chat-msg-name" style="color:${col}">${m.player}:</span> ${m.msg}</div>`;
  }).join('');
  el.scrollTop = el.scrollHeight;
}
async function sendChat() {
  const inp = document.getElementById('chat-input');
  const msg = inp.value.trim(); if (!msg) return;
  inp.value = '';
  const name = (typeof myName === 'string' ? myName : null) || 'Spectator';
  try { await api('POST', '/api/chat', {player_name: name, message: msg}); } catch(e) {}
}

// ─── Game over ────────────────────────────────────────────────────
function showGameOver(state) {
  document.getElementById('go-title').textContent = `🏆 ${state.winner} WINS!`;
  const w = state.players.find(p => p.name === state.winner);
  document.getElementById('go-sub').textContent = w?.model_id || '';
  const sorted  = [...state.players].sort((a, b) => (b.net_worth || 0) - (a.net_worth || 0));
  const medals  = ['🥇','🥈','🥉','4️⃣'];
  document.getElementById('go-lb').innerHTML = sorted.map((p, i) => `
    <div class="lb-row">
      <div class="lb-rank${i===0?' gold':''}">${medals[i] || i+1}</div>
      <div class="lb-av" style="background:${p.color}">${p.avatar || p.name[0]}</div>
      <div class="lb-name">${p.name} <span style="color:var(--text-dim);font-size:10px">${p.model_id}</span></div>
      <div class="lb-worth">$${(p.net_worth || 0).toLocaleString()}</div>
    </div>`).join('');
  document.getElementById('gameover-overlay').classList.remove('hidden');
  showToast(`🏆 ${state.winner} wins!`, 'win');
}

// ─── Tooltip ──────────────────────────────────────────────────────
function showTip(e, pos) {
  if (!G?.board) return;
  const bsp = G.board[pos]; const sp = SPACES[pos]; if (!sp) return;
  const t = document.getElementById('board-tooltip');
  let h = `<div class="tip-title">${sp.i} ${sp.n}</div>`;
  if (sp.g)    h += `<div class="tip-row"><span class="tip-label">Group</span><span class="tip-val" style="color:${GRP_COLOR[sp.g]}">${sp.g}</span></div>`;
  if (sp.pr)   h += `<div class="tip-row"><span class="tip-label">Price</span><span class="tip-val">$${sp.pr}</span></div>`;
  if (sp.r)    h += `<div class="tip-row"><span class="tip-label">Rent</span><span class="tip-val">$${sp.r}</span></div>`;
  if (bsp?.owner) h += `<div class="tip-row"><span class="tip-label">Owner</span><span class="tip-val" style="color:${bsp.owner_color}">${bsp.owner}</span></div>`;
  if (bsp?.hotel) h += `<div class="tip-row"><span class="tip-label">Hotel</span><span class="tip-val">🏨</span></div>`;
  else if (bsp?.houses > 0) h += `<div class="tip-row"><span class="tip-label">Houses</span><span class="tip-val">${'🏠'.repeat(bsp.houses)}</span></div>`;
  if (bsp?.mortgaged) h += `<div class="tip-row"><span class="tip-label">Status</span><span class="tip-val" style="color:#f87171">Mortgaged</span></div>`;
  t.innerHTML = h; t.classList.remove('hidden'); moveTip(e);
}
function moveTip(e) {
  const t  = document.getElementById('board-tooltip');
  const wr = document.getElementById('board-wrapper').getBoundingClientRect();
  let tx = e.clientX - wr.left + 12, ty = e.clientY - wr.top + 12;
  if (tx + t.offsetWidth  > wr.width)  tx -= t.offsetWidth  + 24;
  if (ty + t.offsetHeight > wr.height) ty -= t.offsetHeight + 24;
  t.style.left = tx + 'px'; t.style.top = ty + 'px';
}
function hideTip() { document.getElementById('board-tooltip').classList.add('hidden'); }

// ─── Toast ────────────────────────────────────────────────────────
function showToast(msg, type = 'default') {
  const c = document.getElementById('toast-container');
  const t = document.createElement('div');
  t.className  = `toast toast-${type}`;
  t.textContent = msg;
  c.appendChild(t);
  setTimeout(() => t.remove(), 2600);
}

// ─── URL copy ─────────────────────────────────────────────────────
function copyUrl() {
  navigator.clipboard.writeText(window.location.href).catch(() => {});
  const btn = document.getElementById('copy-btn');
  btn.textContent = 'Copied!'; setTimeout(() => btn.textContent = 'Copy', 1500);
}

// ─── API ──────────────────────────────────────────────────────────
async function api(method, path, body) {
  const r = await fetch(path, {
    method,
    headers: {'Content-Type': 'application/json'},
    body:    body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) { const t = await r.text(); throw new Error(t); }
  return r.json();
}
function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

// ─── Keyboard shortcuts ───────────────────────────────────────────
document.addEventListener('keydown', e => {
  if (e.target.matches('input,select,button,textarea')) return;
  if (e.code === 'Space') { e.preventDefault(); doRoll(); }
  if (e.code === 'KeyE')  doEndTurn();
});
