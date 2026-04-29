"""
INF232 EC2 - Application de Collecte et Analyse Descriptive des Données
Domaines: Santé | Agriculture | Éducation
Auteur: TP INF232
"""

from flask import Flask, request, jsonify, render_template_string
import sqlite3
import json
import statistics
import os
from datetime import datetime
import math

app = Flask(__name__)
DB_PATH = "dataCollect.db"

# ─────────────────────────────────────────────
# BASE DE DONNÉES
# ─────────────────────────────────────────────

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # DOMAINE 1: SANTÉ
    c.execute("""CREATE TABLE IF NOT EXISTS sante (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_nom TEXT NOT NULL,
        age INTEGER NOT NULL,
        sexe TEXT NOT NULL,
        poids REAL NOT NULL,
        taille REAL NOT NULL,
        tension_systolique INTEGER NOT NULL,
        tension_diastolique INTEGER NOT NULL,
        glycemie REAL NOT NULL,
        temperature REAL NOT NULL,
        region TEXT NOT NULL,
        date_collecte TEXT DEFAULT (datetime('now'))
    )""")

    # DOMAINE 2: AGRICULTURE
    c.execute("""CREATE TABLE IF NOT EXISTS agriculture (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agriculteur TEXT NOT NULL,
        region TEXT NOT NULL,
        culture TEXT NOT NULL,
        superficie REAL NOT NULL,
        rendement REAL NOT NULL,
        pluviometrie REAL NOT NULL,
        engrais_kg REAL NOT NULL,
        pesticides_l REAL NOT NULL,
        prix_vente REAL NOT NULL,
        annee INTEGER NOT NULL,
        date_collecte TEXT DEFAULT (datetime('now'))
    )""")

    # DOMAINE 3: ÉDUCATION
    c.execute("""CREATE TABLE IF NOT EXISTS education (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        etudiant_code TEXT NOT NULL,
        etablissement TEXT NOT NULL,
        filiere TEXT NOT NULL,
        niveau TEXT NOT NULL,
        note_maths REAL NOT NULL,
        note_info REAL NOT NULL,
        note_physique REAL NOT NULL,
        note_anglais REAL NOT NULL,
        absences INTEGER NOT NULL,
        region TEXT NOT NULL,
        date_collecte TEXT DEFAULT (datetime('now'))
    )""")

    conn.commit()
    conn.close()


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ─────────────────────────────────────────────
# STATISTIQUES DESCRIPTIVES
# ─────────────────────────────────────────────

def describe(values):
    if not values:
        return {}
    n = len(values)
    mu = statistics.mean(values)
    med = statistics.median(values)
    std = statistics.stdev(values) if n > 1 else 0
    mn = min(values)
    mx = max(values)
    try:
        mode = statistics.mode(values)
    except Exception:
        mode = None
    q1 = sorted(values)[n // 4]
    q3 = sorted(values)[(3 * n) // 4]
    cv = (std / mu * 100) if mu != 0 else 0
    return {
        "n": n, "mean": round(mu, 2), "median": round(med, 2),
        "mode": mode, "std": round(std, 2), "min": round(mn, 2),
        "max": round(mx, 2), "q1": round(q1, 2), "q3": round(q3, 2),
        "range": round(mx - mn, 2), "cv": round(cv, 2)
    }


def freq_table(values):
    counts = {}
    for v in values:
        counts[str(v)] = counts.get(str(v), 0) + 1
    total = len(values)
    return [{"value": k, "count": v, "pct": round(v / total * 100, 1)}
            for k, v in sorted(counts.items(), key=lambda x: -x[1])]


# ─────────────────────────────────────────────
# PAGE PRINCIPALE (SPA PYTHON)
# ─────────────────────────────────────────────

MAIN_PAGE = r"""
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>DataCollect INF232 – Analyse Descriptive</title>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;600;700&family=Syne:wght@400;700;800&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #060612;
    --surface: #0d0d2b;
    --card: #111130;
    --border: #1e1e50;
    --accent1: #4f46e5;
    --accent2: #06b6d4;
    --accent3: #10b981;
    --warn: #f59e0b;
    --text: #e2e8f0;
    --muted: #6b7280;
    --red: #ef4444;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: var(--bg); color: var(--text); font-family: 'Space Grotesk', sans-serif; min-height: 100vh; }

  /* NAV */
  nav {
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    padding: 1rem 2rem;
    display: flex; align-items: center; justify-content: space-between;
    position: sticky; top: 0; z-index: 100;
  }
  .logo { font-family: 'Syne', sans-serif; font-size: 1.4rem; font-weight: 800;
    background: linear-gradient(135deg, var(--accent1), var(--accent2)); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
  .nav-tabs { display: flex; gap: .5rem; }
  .tab-btn {
    padding: .5rem 1.2rem; border-radius: 8px; border: 1px solid var(--border);
    background: transparent; color: var(--muted); cursor: pointer;
    font-family: 'Space Grotesk', sans-serif; font-size: .85rem; font-weight: 600;
    transition: all .2s;
  }
  .tab-btn:hover { border-color: var(--accent2); color: var(--accent2); }
  .tab-btn.active { background: var(--accent1); border-color: var(--accent1); color: #fff; }

  /* LAYOUT */
  .container { max-width: 1200px; margin: 0 auto; padding: 2rem; }
  .section { display: none; }
  .section.active { display: block; }

  /* HERO */
  .hero {
    text-align: center; padding: 4rem 2rem 2rem;
    background: radial-gradient(ellipse 80% 60% at 50% 0%, rgba(79,70,229,.15), transparent);
  }
  .hero h1 { font-family: 'Syne', sans-serif; font-size: 3rem; font-weight: 800; line-height: 1.1; margin-bottom: 1rem; }
  .hero h1 span { background: linear-gradient(90deg, var(--accent1), var(--accent2), var(--accent3));
    -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
  .hero p { color: var(--muted); font-size: 1.1rem; max-width: 600px; margin: 0 auto 2rem; }
  .domains { display: flex; gap: 1rem; justify-content: center; flex-wrap: wrap; margin-top: 2rem; }
  .domain-card {
    background: var(--card); border: 1px solid var(--border);
    border-radius: 16px; padding: 1.5rem 2rem; text-align: center;
    cursor: pointer; transition: all .3s; min-width: 180px;
  }
  .domain-card:hover { transform: translateY(-4px); border-color: var(--accent1); }
  .domain-card .icon { font-size: 2.5rem; margin-bottom: .5rem; }
  .domain-card .name { font-family: 'Syne', sans-serif; font-weight: 700; font-size: 1.1rem; }
  .domain-card .count { color: var(--muted); font-size: .8rem; margin-top: .25rem; }
  .d1 .icon { filter: drop-shadow(0 0 8px var(--red)); }
  .d2 .icon { filter: drop-shadow(0 0 8px var(--accent3)); }
  .d3 .icon { filter: drop-shadow(0 0 8px var(--accent2)); }

  /* FORMS */
  .form-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 1rem; }
  .form-group { display: flex; flex-direction: column; gap: .4rem; }
  label { font-size: .8rem; font-weight: 600; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; }
  input, select {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 10px; padding: .7rem 1rem; color: var(--text);
    font-family: 'Space Grotesk', sans-serif; font-size: .9rem;
    transition: border-color .2s;
  }
  input:focus, select:focus { outline: none; border-color: var(--accent1); }
  select option { background: var(--surface); }

  .btn-primary {
    background: linear-gradient(135deg, var(--accent1), var(--accent2));
    border: none; border-radius: 12px; padding: .9rem 2rem;
    color: #fff; font-family: 'Syne', sans-serif; font-weight: 700;
    font-size: 1rem; cursor: pointer; transition: opacity .2s;
    width: 100%; margin-top: 1rem;
  }
  .btn-primary:hover { opacity: .85; }
  .btn-secondary {
    background: transparent; border: 1px solid var(--border); border-radius: 12px;
    padding: .7rem 1.5rem; color: var(--text); cursor: pointer;
    font-family: 'Space Grotesk', sans-serif; font-size: .9rem; transition: all .2s;
  }
  .btn-secondary:hover { border-color: var(--accent2); color: var(--accent2); }

  /* CARDS */
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 1.5rem; }
  .card-title { font-family: 'Syne', sans-serif; font-weight: 700; font-size: 1.1rem; margin-bottom: 1.2rem;
    display: flex; align-items: center; gap: .5rem; }

  /* STATS GRID */
  .stats-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); gap: .8rem; }
  .stat-item {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 12px; padding: 1rem; text-align: center;
  }
  .stat-label { font-size: .7rem; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; margin-bottom: .3rem; }
  .stat-value { font-family: 'Syne', sans-serif; font-size: 1.4rem; font-weight: 800; color: var(--accent2); }

  /* TABLE */
  .table-wrap { overflow-x: auto; margin-top: 1rem; }
  table { width: 100%; border-collapse: collapse; font-size: .85rem; }
  th { background: var(--surface); color: var(--muted); text-transform: uppercase;
    font-size: .7rem; letter-spacing: .05em; padding: .6rem 1rem; text-align: left; }
  td { padding: .6rem 1rem; border-bottom: 1px solid var(--border); }
  tr:last-child td { border-bottom: none; }
  tr:hover td { background: rgba(79,70,229,.05); }

  /* ALERTS */
  .alert { border-radius: 12px; padding: 1rem 1.2rem; margin: 1rem 0; font-size: .9rem; }
  .alert-success { background: rgba(16,185,129,.1); border: 1px solid var(--accent3); color: var(--accent3); }
  .alert-error { background: rgba(239,68,68,.1); border: 1px solid var(--red); color: var(--red); }

  /* SECTION HEADER */
  .section-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 2rem; flex-wrap: gap: 1rem; }
  .section-title { font-family: 'Syne', sans-serif; font-size: 1.8rem; font-weight: 800; }
  .badge { background: var(--accent1); color: #fff; padding: .2rem .7rem; border-radius: 20px; font-size: .75rem; font-weight: 700; }

  /* HISTOGRAM BARS */
  .hist-bar-wrap { display: flex; flex-direction: column; gap: .4rem; }
  .hist-row { display: flex; align-items: center; gap: .7rem; font-size: .8rem; }
  .hist-label { min-width: 80px; color: var(--muted); text-align: right; font-size: .75rem; }
  .hist-bar { height: 24px; border-radius: 4px; background: linear-gradient(90deg, var(--accent1), var(--accent2)); transition: width .5s; }
  .hist-count { color: var(--muted); font-size: .75rem; min-width: 40px; }

  /* SPINNER */
  .spinner { display: inline-block; width: 18px; height: 18px; border: 2px solid var(--border);
    border-top-color: var(--accent2); border-radius: 50%; animation: spin .6s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }

  .flex-gap { display: flex; gap: 1rem; align-items: center; flex-wrap: wrap; }
  .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; }
  @media (max-width: 700px) { .grid-2 { grid-template-columns: 1fr; } .hero h1 { font-size: 2rem; } }
</style>
</head>
<body>

<nav>
  <div class="logo">📊 DataCollect INF232</div>
  <div class="nav-tabs">
    <button class="tab-btn active" onclick="showSection('accueil')">Accueil</button>
    <button class="tab-btn" onclick="showSection('sante')">🏥 Santé</button>
    <button class="tab-btn" onclick="showSection('agriculture')">🌾 Agriculture</button>
    <button class="tab-btn" onclick="showSection('education')">🎓 Éducation</button>
    <button class="tab-btn" onclick="showSection('analyse')">📈 Analyse</button>
  </div>
</nav>

<!-- ACCUEIL -->
<div id="accueil" class="section active">
  <div class="hero">
    <h1>Collecte & Analyse<br><span>Descriptive des Données</span></h1>
    <p>Application académique INF232 EC2 — 3 domaines actifs : Santé, Agriculture et Éducation au Cameroun</p>
  </div>
  <div class="container">
    <div class="domains">
      <div class="domain-card d1" onclick="showSection('sante')">
        <div class="icon">🏥</div>
        <div class="name">Santé</div>
        <div class="count" id="cnt-sante">— enregistrements</div>
      </div>
      <div class="domain-card d2" onclick="showSection('agriculture')">
        <div class="icon">🌾</div>
        <div class="name">Agriculture</div>
        <div class="count" id="cnt-agri">— enregistrements</div>
      </div>
      <div class="domain-card d3" onclick="showSection('education')">
        <div class="icon">🎓</div>
        <div class="name">Éducation</div>
        <div class="count" id="cnt-edu">— enregistrements</div>
      </div>
    </div>
    <br>
    <div class="grid-2" style="margin-top:2rem">
      <div class="card">
        <div class="card-title">📋 Objectifs du TP</div>
        <ul style="color:var(--muted);line-height:2;padding-left:1.2rem;font-size:.9rem">
          <li>Collecte structurée de données multi-domaines</li>
          <li>Statistiques descriptives automatiques</li>
          <li>Visualisation des distributions</li>
          <li>Export et archivage des données</li>
        </ul>
      </div>
      <div class="card">
        <div class="card-title">🔬 Statistiques calculées</div>
        <ul style="color:var(--muted);line-height:2;padding-left:1.2rem;font-size:.9rem">
          <li>Tendance centrale : Moyenne, Médiane, Mode</li>
          <li>Dispersion : Écart-type, Variance, CV</li>
          <li>Quartiles Q1, Q3, Étendue</li>
          <li>Tableaux de fréquences</li>
        </ul>
      </div>
    </div>
  </div>
</div>

<!-- SANTÉ -->
<div id="sante" class="section">
<div class="container">
  <div class="section-header">
    <div class="section-title">🏥 Santé — Collecte</div>
    <button class="btn-secondary" onclick="loadData('sante')">📊 Voir données</button>
  </div>
  <div class="grid-2">
    <div class="card">
      <div class="card-title">➕ Nouveau patient</div>
      <div id="alert-sante"></div>
      <div class="form-grid">
        <div class="form-group"><label>Nom du patient</label><input id="s_nom" placeholder="Ex: Jean Mbarga"></div>
        <div class="form-group"><label>Âge (ans)</label><input id="s_age" type="number" min="0" max="120" placeholder="25"></div>
        <div class="form-group"><label>Sexe</label>
          <select id="s_sexe"><option value="M">Masculin</option><option value="F">Féminin</option></select></div>
        <div class="form-group"><label>Poids (kg)</label><input id="s_poids" type="number" step="0.1" placeholder="70.5"></div>
        <div class="form-group"><label>Taille (cm)</label><input id="s_taille" type="number" step="0.1" placeholder="170"></div>
        <div class="form-group"><label>Tension systolique (mmHg)</label><input id="s_sys" type="number" placeholder="120"></div>
        <div class="form-group"><label>Tension diastolique (mmHg)</label><input id="s_dia" type="number" placeholder="80"></div>
        <div class="form-group"><label>Glycémie (g/L)</label><input id="s_glyc" type="number" step="0.01" placeholder="0.9"></div>
        <div class="form-group"><label>Température (°C)</label><input id="s_temp" type="number" step="0.1" placeholder="37.0"></div>
        <div class="form-group"><label>Région</label>
          <select id="s_region">
            <option>Centre</option><option>Littoral</option><option>Ouest</option>
            <option>Nord</option><option>Adamaoua</option><option>Est</option>
            <option>Sud</option><option>Sud-Ouest</option><option>Nord-Ouest</option><option>Extrême-Nord</option>
          </select></div>
      </div>
      <button class="btn-primary" onclick="submitSante()">💾 Enregistrer</button>
    </div>
    <div class="card" id="sante-data-card">
      <div class="card-title">📋 Données collectées</div>
      <div id="sante-table-wrap"><p style="color:var(--muted);font-size:.9rem">Cliquez "Voir données" pour charger.</p></div>
    </div>
  </div>
</div></div>

<!-- AGRICULTURE -->
<div id="agriculture" class="section">
<div class="container">
  <div class="section-header">
    <div class="section-title">🌾 Agriculture — Collecte</div>
    <button class="btn-secondary" onclick="loadData('agriculture')">📊 Voir données</button>
  </div>
  <div class="grid-2">
    <div class="card">
      <div class="card-title">➕ Nouvelle parcelle</div>
      <div id="alert-agri"></div>
      <div class="form-grid">
        <div class="form-group"><label>Agriculteur</label><input id="a_agri" placeholder="Ex: Paul Atanga"></div>
        <div class="form-group"><label>Région</label>
          <select id="a_region"><option>Centre</option><option>Littoral</option><option>Ouest</option>
            <option>Nord</option><option>Adamaoua</option><option>Est</option><option>Sud</option>
            <option>Sud-Ouest</option><option>Nord-Ouest</option><option>Extrême-Nord</option></select></div>
        <div class="form-group"><label>Culture</label>
          <select id="a_culture"><option>Maïs</option><option>Cacao</option><option>Café</option>
            <option>Manioc</option><option>Plantain</option><option>Riz</option><option>Coton</option><option>Soja</option></select></div>
        <div class="form-group"><label>Superficie (ha)</label><input id="a_sup" type="number" step="0.1" placeholder="2.5"></div>
        <div class="form-group"><label>Rendement (T/ha)</label><input id="a_rend" type="number" step="0.01" placeholder="1.8"></div>
        <div class="form-group"><label>Pluviométrie (mm)</label><input id="a_pluv" type="number" placeholder="1200"></div>
        <div class="form-group"><label>Engrais (kg)</label><input id="a_engrais" type="number" placeholder="50"></div>
        <div class="form-group"><label>Pesticides (L)</label><input id="a_pest" type="number" step="0.1" placeholder="5"></div>
        <div class="form-group"><label>Prix vente (FCFA/kg)</label><input id="a_prix" type="number" placeholder="350"></div>
        <div class="form-group"><label>Année</label><input id="a_annee" type="number" placeholder="2024" min="2000" max="2030"></div>
      </div>
      <button class="btn-primary" onclick="submitAgri()">💾 Enregistrer</button>
    </div>
    <div class="card">
      <div class="card-title">📋 Données collectées</div>
      <div id="agri-table-wrap"><p style="color:var(--muted);font-size:.9rem">Cliquez "Voir données" pour charger.</p></div>
    </div>
  </div>
</div></div>

<!-- ÉDUCATION -->
<div id="education" class="section">
<div class="container">
  <div class="section-header">
    <div class="section-title">🎓 Éducation — Collecte</div>
    <button class="btn-secondary" onclick="loadData('education')">📊 Voir données</button>
  </div>
  <div class="grid-2">
    <div class="card">
      <div class="card-title">➕ Nouvel étudiant</div>
      <div id="alert-edu"></div>
      <div class="form-grid">
        <div class="form-group"><label>Code étudiant</label><input id="e_code" placeholder="Ex: UY1-2024-001"></div>
        <div class="form-group"><label>Établissement</label><input id="e_etab" placeholder="Ex: UY1 Yaoundé"></div>
        <div class="form-group"><label>Filière</label>
          <select id="e_filiere"><option>Informatique</option><option>Mathématiques</option>
            <option>Physique</option><option>Biologie</option><option>Génie Civil</option>
            <option>Génie Électrique</option><option>Économie</option></select></div>
        <div class="form-group"><label>Niveau</label>
          <select id="e_niveau"><option>L1</option><option>L2</option><option>L3</option>
            <option>M1</option><option>M2</option><option>Doctorat</option></select></div>
        <div class="form-group"><label>Note Maths /20</label><input id="e_math" type="number" step="0.5" min="0" max="20" placeholder="14"></div>
        <div class="form-group"><label>Note Info /20</label><input id="e_info" type="number" step="0.5" min="0" max="20" placeholder="15"></div>
        <div class="form-group"><label>Note Physique /20</label><input id="e_phy" type="number" step="0.5" min="0" max="20" placeholder="12"></div>
        <div class="form-group"><label>Note Anglais /20</label><input id="e_ang" type="number" step="0.5" min="0" max="20" placeholder="13"></div>
        <div class="form-group"><label>Absences (heures)</label><input id="e_abs" type="number" min="0" placeholder="4"></div>
        <div class="form-group"><label>Région</label>
          <select id="e_region"><option>Centre</option><option>Littoral</option><option>Ouest</option>
            <option>Nord</option><option>Adamaoua</option><option>Est</option><option>Sud</option>
            <option>Sud-Ouest</option><option>Nord-Ouest</option><option>Extrême-Nord</option></select></div>
      </div>
      <button class="btn-primary" onclick="submitEdu()">💾 Enregistrer</button>
    </div>
    <div class="card">
      <div class="card-title">📋 Données collectées</div>
      <div id="edu-table-wrap"><p style="color:var(--muted);font-size:.9rem">Cliquez "Voir données" pour charger.</p></div>
    </div>
  </div>
</div></div>

<!-- ANALYSE -->
<div id="analyse" class="section">
<div class="container">
  <div class="section-header">
    <div class="section-title">📈 Analyse Descriptive</div>
  </div>
  <div class="flex-gap" style="margin-bottom:1.5rem">
    <button class="btn-secondary" onclick="analyseData('sante')">🏥 Analyser Santé</button>
    <button class="btn-secondary" onclick="analyseData('agriculture')">🌾 Analyser Agriculture</button>
    <button class="btn-secondary" onclick="analyseData('education')">🎓 Analyser Éducation</button>
  </div>
  <div id="analyse-content">
    <div class="card" style="text-align:center;padding:3rem">
      <p style="font-size:3rem">📊</p>
      <p style="color:var(--muted);margin-top:.5rem">Sélectionnez un domaine pour lancer l'analyse</p>
    </div>
  </div>
</div></div>

<script>
// ── Navigation ──
function showSection(id) {
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  const btns = document.querySelectorAll('.tab-btn');
  const map = {accueil:0, sante:1, agriculture:2, education:3, analyse:4};
  if (map[id] !== undefined) btns[map[id]].classList.add('active');
  if (id === 'accueil') loadCounts();
}

async function loadCounts() {
  try {
    const r = await fetch('/api/counts');
    const d = await r.json();
    document.getElementById('cnt-sante').textContent = d.sante + ' enregistrements';
    document.getElementById('cnt-agri').textContent = d.agriculture + ' enregistrements';
    document.getElementById('cnt-edu').textContent = d.education + ' enregistrements';
  } catch {}
}

// ── Soumissions ──
function val(id) { return document.getElementById(id).value; }

async function submitSante() {
  const body = {
    patient_nom: val('s_nom'), age: val('s_age'), sexe: val('s_sexe'),
    poids: val('s_poids'), taille: val('s_taille'),
    tension_systolique: val('s_sys'), tension_diastolique: val('s_dia'),
    glycemie: val('s_glyc'), temperature: val('s_temp'), region: val('s_region')
  };
  await submit('/api/sante', body, 'alert-sante', ['s_nom','s_age','s_poids','s_taille','s_sys','s_dia','s_glyc','s_temp']);
}

async function submitAgri() {
  const body = {
    agriculteur: val('a_agri'), region: val('a_region'), culture: val('a_culture'),
    superficie: val('a_sup'), rendement: val('a_rend'), pluviometrie: val('a_pluv'),
    engrais_kg: val('a_engrais'), pesticides_l: val('a_pest'),
    prix_vente: val('a_prix'), annee: val('a_annee')
  };
  await submit('/api/agriculture', body, 'alert-agri', ['a_agri','a_sup','a_rend','a_pluv','a_engrais','a_pest','a_prix','a_annee']);
}

async function submitEdu() {
  const body = {
    etudiant_code: val('e_code'), etablissement: val('e_etab'), filiere: val('e_filiere'),
    niveau: val('e_niveau'), note_maths: val('e_math'), note_info: val('e_info'),
    note_physique: val('e_phy'), note_anglais: val('e_ang'),
    absences: val('e_abs'), region: val('e_region')
  };
  await submit('/api/education', body, 'alert-edu', ['e_code','e_etab','e_math','e_info','e_phy','e_ang','e_abs']);
}

async function submit(url, body, alertId, requiredIds) {
  const alertEl = document.getElementById(alertId);
  for (const id of requiredIds) {
    if (!document.getElementById(id).value) {
      alertEl.innerHTML = '<div class="alert alert-error">⚠️ Veuillez remplir tous les champs obligatoires.</div>';
      return;
    }
  }
  try {
    const r = await fetch(url, { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body) });
    const d = await r.json();
    if (d.success) {
      alertEl.innerHTML = '<div class="alert alert-success">✅ ' + d.message + '</div>';
      setTimeout(() => alertEl.innerHTML = '', 4000);
    } else {
      alertEl.innerHTML = '<div class="alert alert-error">❌ ' + (d.error || 'Erreur') + '</div>';
    }
  } catch(e) {
    alertEl.innerHTML = '<div class="alert alert-error">❌ Erreur réseau : ' + e.message + '</div>';
  }
}

// ── Chargement données ──
async function loadData(domain) {
  const wrapId = {'sante':'sante-table-wrap','agriculture':'agri-table-wrap','education':'edu-table-wrap'}[domain];
  const wrap = document.getElementById(wrapId);
  wrap.innerHTML = '<div class="spinner"></div>';
  try {
    const r = await fetch('/api/' + domain + '/list');
    const d = await r.json();
    if (!d.data || d.data.length === 0) {
      wrap.innerHTML = '<p style="color:var(--muted)">Aucune donnée. Commencez par enregistrer.</p>';
      return;
    }
    const cols = Object.keys(d.data[0]).filter(k => k !== 'id' && k !== 'date_collecte');
    let html = '<div class="table-wrap"><table><thead><tr>' +
      cols.map(c => `<th>${c}</th>`).join('') +
      '</tr></thead><tbody>';
    d.data.slice(-10).reverse().forEach(row => {
      html += '<tr>' + cols.map(c => `<td>${row[c] ?? ''}</td>`).join('') + '</tr>';
    });
    html += '</tbody></table></div>';
    html += `<p style="color:var(--muted);font-size:.75rem;margin-top:.5rem">Affichage des 10 derniers sur ${d.total} enregistrements</p>`;
    wrap.innerHTML = html;
  } catch(e) {
    wrap.innerHTML = '<p style="color:var(--red)">Erreur : ' + e.message + '</p>';
  }
}

// ── Analyse ──
async function analyseData(domain) {
  const ac = document.getElementById('analyse-content');
  ac.innerHTML = '<div style="text-align:center;padding:2rem"><div class="spinner"></div><p style="margin-top:.5rem;color:var(--muted)">Calcul des statistiques…</p></div>';
  try {
    const r = await fetch('/api/' + domain + '/analyse');
    const d = await r.json();
    if (d.error) { ac.innerHTML = '<div class="alert alert-error">' + d.error + '</div>'; return; }
    let html = '';
    for (const [col, stats] of Object.entries(d.stats)) {
      html += `<div class="card" style="margin-bottom:1.5rem">
        <div class="card-title">📊 ${col.replace(/_/g,' ').toUpperCase()} <span class="badge">n = ${stats.n}</span></div>
        <div class="stats-grid">
          <div class="stat-item"><div class="stat-label">Moyenne</div><div class="stat-value">${stats.mean}</div></div>
          <div class="stat-item"><div class="stat-label">Médiane</div><div class="stat-value">${stats.median}</div></div>
          <div class="stat-item"><div class="stat-label">Écart-type</div><div class="stat-value">${stats.std}</div></div>
          <div class="stat-item"><div class="stat-label">Min</div><div class="stat-value">${stats.min}</div></div>
          <div class="stat-item"><div class="stat-label">Max</div><div class="stat-value">${stats.max}</div></div>
          <div class="stat-item"><div class="stat-label">Q1</div><div class="stat-value">${stats.q1}</div></div>
          <div class="stat-item"><div class="stat-label">Q3</div><div class="stat-value">${stats.q3}</div></div>
          <div class="stat-item"><div class="stat-label">CV (%)</div><div class="stat-value">${stats.cv}</div></div>
        </div>
      </div>`;
    }
    if (d.freq) {
      html += '<div class="card"><div class="card-title">📊 Distributions catégorielles</div>';
      for (const [col, freqs] of Object.entries(d.freq)) {
        const maxCount = Math.max(...freqs.map(f => f.count));
        html += `<div style="margin-bottom:1.5rem"><p style="color:var(--muted);font-size:.8rem;text-transform:uppercase;margin-bottom:.5rem">${col.replace(/_/g,' ')}</p>`;
        html += '<div class="hist-bar-wrap">';
        freqs.forEach(f => {
          const w = Math.max(4, (f.count / maxCount) * 300);
          html += `<div class="hist-row">
            <span class="hist-label">${f.value}</span>
            <div class="hist-bar" style="width:${w}px"></div>
            <span class="hist-count">${f.count} (${f.pct}%)</span>
          </div>`;
        });
        html += '</div></div>';
      }
      html += '</div>';
    }
    ac.innerHTML = html || '<p style="color:var(--muted)">Pas assez de données pour l\'analyse.</p>';
  } catch(e) {
    ac.innerHTML = '<div class="alert alert-error">Erreur : ' + e.message + '</div>';
  }
}

loadCounts();
</script>
</body>
</html>
"""


# ─────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────

@app.route("/")
def index():
    return render_template_string(MAIN_PAGE)


# ── SANTÉ ──
@app.route("/api/sante", methods=["POST"])
def add_sante():
    try:
        d = request.json
        conn = get_conn()
        conn.execute("""INSERT INTO sante
            (patient_nom,age,sexe,poids,taille,tension_systolique,tension_diastolique,glycemie,temperature,region)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (d["patient_nom"], int(d["age"]), d["sexe"],
             float(d["poids"]), float(d["taille"]),
             int(d["tension_systolique"]), int(d["tension_diastolique"]),
             float(d["glycemie"]), float(d["temperature"]), d["region"]))
        conn.commit(); conn.close()
        return jsonify({"success": True, "message": "Patient enregistré avec succès."})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route("/api/sante/list")
def list_sante():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM sante ORDER BY id DESC LIMIT 200").fetchall()
    total = conn.execute("SELECT COUNT(*) FROM sante").fetchone()[0]
    conn.close()
    return jsonify({"data": [dict(r) for r in rows], "total": total})


@app.route("/api/sante/analyse")
def analyse_sante():
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM sante").fetchall()]
    conn.close()
    if len(rows) < 2:
        return jsonify({"error": "Minimum 2 enregistrements requis pour l'analyse."})
    num_cols = ["age","poids","taille","tension_systolique","tension_diastolique","glycemie","temperature"]
    cat_cols = ["sexe","region"]
    stats = {c: describe([r[c] for r in rows]) for c in num_cols}
    freq = {c: freq_table([r[c] for r in rows]) for c in cat_cols}
    return jsonify({"stats": stats, "freq": freq})


# ── AGRICULTURE ──
@app.route("/api/agriculture", methods=["POST"])
def add_agriculture():
    try:
        d = request.json
        conn = get_conn()
        conn.execute("""INSERT INTO agriculture
            (agriculteur,region,culture,superficie,rendement,pluviometrie,engrais_kg,pesticides_l,prix_vente,annee)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (d["agriculteur"], d["region"], d["culture"],
             float(d["superficie"]), float(d["rendement"]),
             float(d["pluviometrie"]), float(d["engrais_kg"]),
             float(d["pesticides_l"]), float(d["prix_vente"]), int(d["annee"])))
        conn.commit(); conn.close()
        return jsonify({"success": True, "message": "Parcelle enregistrée avec succès."})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route("/api/agriculture/list")
def list_agriculture():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM agriculture ORDER BY id DESC LIMIT 200").fetchall()
    total = conn.execute("SELECT COUNT(*) FROM agriculture").fetchone()[0]
    conn.close()
    return jsonify({"data": [dict(r) for r in rows], "total": total})


@app.route("/api/agriculture/analyse")
def analyse_agriculture():
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM agriculture").fetchall()]
    conn.close()
    if len(rows) < 2:
        return jsonify({"error": "Minimum 2 enregistrements requis pour l'analyse."})
    num_cols = ["superficie","rendement","pluviometrie","engrais_kg","pesticides_l","prix_vente"]
    cat_cols = ["region","culture"]
    stats = {c: describe([r[c] for r in rows]) for c in num_cols}
    freq = {c: freq_table([r[c] for r in rows]) for c in cat_cols}
    return jsonify({"stats": stats, "freq": freq})


# ── ÉDUCATION ──
@app.route("/api/education", methods=["POST"])
def add_education():
    try:
        d = request.json
        conn = get_conn()
        conn.execute("""INSERT INTO education
            (etudiant_code,etablissement,filiere,niveau,note_maths,note_info,note_physique,note_anglais,absences,region)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (d["etudiant_code"], d["etablissement"], d["filiere"], d["niveau"],
             float(d["note_maths"]), float(d["note_info"]),
             float(d["note_physique"]), float(d["note_anglais"]),
             int(d["absences"]), d["region"]))
        conn.commit(); conn.close()
        return jsonify({"success": True, "message": "Étudiant enregistré avec succès."})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route("/api/education/list")
def list_education():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM education ORDER BY id DESC LIMIT 200").fetchall()
    total = conn.execute("SELECT COUNT(*) FROM education").fetchone()[0]
    conn.close()
    return jsonify({"data": [dict(r) for r in rows], "total": total})


@app.route("/api/education/analyse")
def analyse_education():
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM education").fetchall()]
    conn.close()
    if len(rows) < 2:
        return jsonify({"error": "Minimum 2 enregistrements requis pour l'analyse."})
    num_cols = ["note_maths","note_info","note_physique","note_anglais","absences"]
    cat_cols = ["filiere","niveau","region"]
    stats = {c: describe([r[c] for r in rows]) for c in num_cols}
    freq = {c: freq_table([r[c] for r in rows]) for c in cat_cols}
    return jsonify({"stats": stats, "freq": freq})


# ── COUNTS ──
@app.route("/api/counts")
def counts():
    conn = get_conn()
    s = conn.execute("SELECT COUNT(*) FROM sante").fetchone()[0]
    a = conn.execute("SELECT COUNT(*) FROM agriculture").fetchone()[0]
    e = conn.execute("SELECT COUNT(*) FROM education").fetchone()[0]
    conn.close()
    return jsonify({"sante": s, "agriculture": a, "education": e})


# ─────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
