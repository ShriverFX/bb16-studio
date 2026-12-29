// Défi du jour de Hard Gamer Quiz : les réponses et le score restent dans le navigateur.
// Seul envoi : un compteur anonyme sans cookie (visites, parties commencées et finies, clics Play).
"use strict";
(() => {
const DEFIS = window.DEFIS, T = window.TXT, f = (s, v) => s.replace(/\{(\w)\}/g, (_, k) => v[k]);
const JOUR1 = Date.UTC(2026, 11, 24), TEMPS = 15, LIEN = T.lien;
const PLAY = `https://play.google.com/store/apps/details?id=com.hgq.app&referrer=utm_source%3Dsite%26utm_medium%3D${T.camp}%26utm_campaign%3Ddefi_du_jour`;
const app = document.getElementById("app"), mode = document.getElementById("mode");
const d = new Date(), numero = Math.max(1, Math.floor((Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) - JOUR1) / 864e5) + 1);
const compter = (quoi) => {
  if (location.hostname !== "bb16studio.com") return;
  const cle = `${document.documentElement.lang}-${quoi}-${d.toISOString().slice(0, 10)}`;
  try { fetch(`https://abacus.jasoncameron.dev/hit/bb16studio-defi/${cle}`, { credentials: "omit", referrerPolicy: "no-referrer", keepalive: true }).catch(() => {}); } catch { /* le jeu continue sans compteur */ }
};
let stream = false, n = numero, q = 0, res = [], minuteur = 0;
const lire = (k) => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } };
const ecrire = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* navigation privée */ } };
const el = (t, p = {}, ...c) => { const e = Object.assign(document.createElement(t), p); e.append(...c); return e; };
const montrer = (...c) => { clearInterval(minuteur); app.replaceChildren(...c); scrollTo(0, 0); };
const carres = () => res.map((r) => (r ? "🟩" : "🟥")).join("");
const score = () => res.filter(Boolean).length;

function accueil() {
  q = 0; res = [];
  if (!stream) { question(); return; } // la première question sert d'accueil : un clic de moins avant de jouer
  montrer(
    el("h1", { textContent: T.titre }),
    el("p", { className: "dim", textContent: f(T.intro, { n }) }),
    el("p", { className: "dim", textContent: T.stream }),
    el("div", { className: "row" }, el("button", { className: "main", textContent: T.jouer, onclick: question })));
}

function question() {
  const [texte, choix, bon, info] = DEFIS[(n - 1) % DEFIS.length][q];
  const premiere = q === 0 && !stream, chrono = !stream && !premiere;
  const barre = el("i"), reste = el("span", { textContent: !chrono ? "" : `${TEMPS} s` });
  const boutons = choix.map((c, i) => el("button", { type: "button", onclick: () => repondre(i) }, el("b", { textContent: "ABCD"[i] }), el("span", { textContent: c })));
  const suite = el("div");
  let fini = false;
  function repondre(i) {
    if (fini) return;
    fini = true; clearInterval(minuteur); if (premiere) compter("debut"); res.push(i === bon);
    boutons.forEach((b, j) => { b.disabled = true; if (j === bon) b.classList.add("ok"); else if (j === i) b.classList.add("ko"); });
    const b = el("button", { className: "main", textContent: q < 9 ? T.suivante : T.voir, onclick: () => { q += 1; if (q < 10) question(); else fin(true); } });
    suite.replaceChildren(el("div", { className: "exp" }, el("strong", { textContent: i === bon ? T.ok : i < 0 ? T.tard : T.ko }), info, b));
    b.focus({ preventScroll: true }); suite.scrollIntoView({ block: "nearest" });
  }
  const tete = premiere ? [el("h1", { textContent: T.titre }), el("p", { className: "dim", textContent: `${f(T.intro, { n })} ${f(T.regle, { t: TEMPS })}` })] : [];
  const pied = premiere ? [el("p", { className: "small dim lien" }, "Hard Gamer Quiz · ", el("a", { href: PLAY, textContent: T.play, onclick: () => compter("play") }))] : [];
  montrer(
    ...tete, el("div", { className: "top" }, el("span", { textContent: f(T.q, { n: q + 1 }) }), reste),
    el("div", { className: "bar", hidden: !chrono }, barre),
    el("h2", { textContent: texte }), el("div", { className: "ans" }, ...boutons), suite, ...pied);
  if (chrono) {
    const debut = performance.now();
    minuteur = setInterval(() => {
      const t = TEMPS - (performance.now() - debut) / 1000;
      barre.style.width = `${Math.max(0, (t / TEMPS) * 100)}%`; reste.textContent = `${Math.max(0, Math.ceil(t))} s`;
      if (t <= 0) repondre(-1);
    }, 100);
  }
  question.repondre = repondre;
}

function fin(nouveau) {
  question.repondre = null;
  if (nouveau) compter("fin");
  if (nouveau && !stream && n === numero) ecrire(T.cle, { n, res });
  const s = score(), rang = T.rangs[s < 4 ? 0 : s < 7 ? 1 : s < 9 ? 2 : 3];
  const texte = f(T.partage, { n, s, c: carres() });
  const copier = el("button", { type: "button", textContent: T.copier, onclick: async () => { try { await navigator.clipboard.writeText(`${texte} ${LIEN}`); copier.textContent = T.copie; } catch { copier.textContent = T.echec; } } });
  const partage = el("div", { className: "row" });
  if (navigator.share) partage.append(el("button", { className: "main", type: "button", textContent: T.defier, onclick: () => navigator.share({ text: texte, url: LIEN }).catch(() => {}) }));
  partage.append(
    el("a", { className: "btn", target: "_blank", rel: "noopener", textContent: T.x, href: `https://x.com/intent/post?text=${encodeURIComponent(texte)}&url=${encodeURIComponent(LIEN)}` }),
    el("a", { className: "btn", target: "_blank", rel: "noopener", textContent: T.wa, href: `https://wa.me/?text=${encodeURIComponent(`${texte} ${LIEN}`)}` }), copier);
  const bas = stream
    ? el("div", { className: "row" }, el("button", { className: "main", type: "button", textContent: T.apres, onclick: () => { n += 1; accueil(); } }))
    : el("p", { className: "dim", textContent: T.prochain });
  montrer(
    el("p", { className: "dim", textContent: f(T.defi, { n }) }), el("div", { className: "score", textContent: `${s}/10` }), el("h2", { textContent: rang }), el("div", { className: "sq", textContent: carres() }),
    partage, bas,
    el("section", { className: "app" }, el("h2", { textContent: T.plus }), el("p", { className: "dim", textContent: T.app }), el("a", { className: "btn main", href: PLAY, onclick: () => compter("play"), textContent: T.play })));
}

mode.onclick = () => { stream = !stream; document.body.classList.toggle("stream", stream); mode.setAttribute("aria-pressed", stream); mode.textContent = stream ? T.modeN : T.modeS; n = numero; question.repondre = null; demarrer(); };
addEventListener("keydown", (e) => { const i = "abcd1234".indexOf(e.key.toLowerCase()) % 4; if (i >= 0 && question.repondre && !e.ctrlKey && !e.metaKey) question.repondre(i); });
function demarrer() { const v = lire(T.cle); if (!stream && v && v.n === numero && Array.isArray(v.res) && v.res.length === 10) { res = v.res; fin(false); } else accueil(); }
demarrer();
compter("vue");
})();
