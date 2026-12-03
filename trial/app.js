// ためし版 概算見積もり の仕組み
// ・ログインは見かけだけ（ためし用のお客様1社）。本番はサーバーで確かめる。
// ・作った見積書は、このブラウザの中（localStorage）に覚える。本番はサーバーにしまい、本社が一覧で見る。
"use strict";

const Trial = (() => {
  // ためし用のお客様（本番は、本社がのせた「得意先コード・会社名」の名簿を使う）
  const CUSTOMERS = { "100001": { name: "（見本）テスト電設株式会社 本店", pw: "test1234" } };
  const KEY_LOGIN = "hp_trial_login";
  const KEY_HISTORY = "hp_trial_history";

  function login(code, pw) {
    const c = CUSTOMERS[code];
    if (!c || c.pw !== pw) return false;
    localStorage.setItem(KEY_LOGIN, JSON.stringify({ code, name: c.name }));
    return true;
  }
  function current() {
    try { return JSON.parse(localStorage.getItem(KEY_LOGIN)); } catch { return null; }
  }
  function logout() { localStorage.removeItem(KEY_LOGIN); }
  function history() {
    try { return JSON.parse(localStorage.getItem(KEY_HISTORY)) || []; } catch { return []; }
  }
  function saveHistory(list) { localStorage.setItem(KEY_HISTORY, JSON.stringify(list)); }
  return { login, current, logout, history, saveHistory };
})();

// ---- 製品のデータ（data.js の window.CATALOG）を使いやすくする ----
const Cat = (() => {
  const C = window.CATALOG || { products: [], upper: [], holes: [] };
  const byCode = Object.fromEntries(C.products.map((p) => [p.code, p]));
  // 大きさごと（例：MHK900）に部材をまとめる
  const groups = {};
  for (const p of C.products) {
    const key = p.series + p.size;
    (groups[key] = groups[key] || { key, series: p.series, size: p.size, parts: [] }).parts.push(p);
  }
  const groupList = Object.values(groups).sort((a, b) => (a.series > b.series ? 1 : a.series < b.series ? -1 : a.size - b.size));
  const upperByCode = Object.fromEntries(C.upper.map((u, i) => [String(i), u]));
  return { C, byCode, groups, groupList, upperByCode };
})();

// 標準の部材（(M)・直壁でないもの）
function isStandard(p) { return !/（M）|（直壁）/.test(p.name); }

// 内側の高さから、上部＋中間＋下部の組み合わせを自動で選ぶ。
// 上部・下部は 150 を先にためし、中間はなるべく少ない個数で（同じ個数なら大きいものから）。
function autoCompose(groupKey, h) {
  const g = Cat.groups[groupKey];
  if (!g) return null;
  const std = g.parts.filter(isStandard);
  const tops = std.filter((p) => p.role === "上部").sort((a, b) => a.h - b.h);
  const bottoms = std.filter((p) => p.role === "下部").sort((a, b) => a.h - b.h);
  const mids = std.filter((p) => p.role === "中間").sort((a, b) => b.h - a.h);
  let best = null;
  for (const t of tops) {
    for (const b of bottoms) {
      const rest = h - t.h - b.h;
      if (rest < 0) continue;
      const combo = rest === 0 ? [] : findMids(mids, rest, 4);
      if (combo === null) continue;
      // カタログの標準は（Ⅰ）150上＋150下・（Ⅱ）150上＋350下。350上（Ⅲ・Ⅳ）はお問い合わせ扱いなので後回し。
      // 中間の個数が少ないほうを優先し、300中（注文生産品）はなるべく使わない。
      const uses300 = combo.filter((c) => Cat.byCode[c].h === 300).length;
      const score = (t.h > 150 ? 100 : 0) + combo.length * 10 + uses300 * 3 + (b.h > 150 ? 5 : 0);
      if (!best || score < best.score) best = { score, top: t.code, bottom: b.code, mids: combo };
    }
  }
  if (!best) return null;
  // 同じ中間はまとめて「個数」にする
  const count = {};
  best.mids.forEach((c) => { count[c] = (count[c] || 0) + 1; });
  return { top: best.top, bottom: best.bottom, mids: Object.entries(count).map(([code, qty]) => ({ code, qty })) };
}
function findMids(mids, rest, maxN) {
  // 個数の少ない順にさがす
  // 同じ個数の中では、300中（注文生産品）の少ないものを選ぶ
  for (let n = 1; n <= maxN; n++) {
    const all = [];
    search(mids, rest, n, 0, [], all);
    if (all.length) {
      const n300 = (c) => c.filter((code) => Cat.byCode[code].h === 300).length;
      all.sort((a, b) => n300(a) - n300(b));
      return all[0];
    }
  }
  return null;
}
function search(mids, rest, n, start, now, all) {
  if (n === 0) { if (rest === 0) all.push(now.slice()); return; }
  for (let i = start; i < mids.length; i++) {
    if (mids[i].h > rest) continue;
    now.push(mids[i].code);
    search(mids, rest - mids[i].h, n - 1, i, now, all);
    now.pop();
  }
}

// ハンドホール1つ分の明細（部材・縁塊など・穴加工）を作る
function itemLines(item) {
  const lines = [];
  const sets = Math.max(1, Number(item.sets) || 1);
  const add = (name, code, qtyPerSet, unit, price) => {
    if (!qtyPerSet) return;
    const qty = qtyPerSet * sets;
    lines.push({ name, code, qty, unit, price, amount: price == null ? null : price * qty });
  };
  const part = (code) => Cat.byCode[code];
  if (item.top && part(item.top)) add(part(item.top).name, item.top, 1, "個", part(item.top).price);
  (item.mids || []).forEach((m) => { const p = part(m.code); if (p) add(p.name, m.code, Number(m.qty) || 0, "個", p.price); });
  if (item.bottom && part(item.bottom)) add(part(item.bottom).name, item.bottom, 1, "個", part(item.bottom).price);
  if (item.base && part(item.base)) add(part(item.base).name, item.base, 1, "個", part(item.base).price);
  (item.uppers || []).forEach((u) => { const p = Cat.upperByCode[u.id]; if (p) add(p.name, p.code, Number(u.qty) || 0, "個", p.price); });
  (item.holes || []).forEach((h) => {
    const hp = Cat.C.holes.find((x) => x.d === Number(h.d));
    if (hp) add(`穴加工 φ${hp.d}`, "", Number(h.qty) || 0, "か所", hp.price);
  });
  return lines;
}

// 内側の高さ（上部＋中間＋下部の高さの合計）
function innerHeight(item) {
  const p = (c) => Cat.byCode[c];
  let h = 0;
  if (item.top && p(item.top)) h += p(item.top).h;
  if (item.bottom && p(item.bottom)) h += p(item.bottom).h;
  (item.mids || []).forEach((m) => { if (p(m.code)) h += p(m.code).h * (Number(m.qty) || 0); });
  return h;
}

const yen = (n) => (n == null ? "お問い合わせ" : n.toLocaleString("ja-JP"));
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
