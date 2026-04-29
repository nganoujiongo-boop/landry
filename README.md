# DataCollect INF232 EC2
Application de collecte et analyse descriptive des données  
**Domaines : Santé | Agriculture | Éducation**

---

## Structure du projet
```
dataCollect/
├── app.py            # Application Flask principale
├── requirements.txt  # Dépendances Python
├── render.yaml       # Config déploiement Render
└── README.md
```

---

## Lancer en local
```bash
pip install -r requirements.txt
python app.py
# Ouvrir http://localhost:5000
```

---

## Déploiement sur Render (étapes détaillées)

### 1. Créer un dépôt GitHub
```bash
git init
git add .
git commit -m "INF232 DataCollect v1"
git branch -M main
git remote add origin https://github.com/<votre-username>/datacollect-inf232.git
git push -u origin main
```

### 2. Créer un compte sur Render
- Aller sur https://render.com
- S'inscrire avec GitHub (recommandé)

### 3. Créer un Web Service
- Tableau de bord → **New** → **Web Service**
- Connecter le dépôt GitHub
- Configurer :
  - **Name** : datacollect-inf232
  - **Runtime** : Python 3
  - **Build Command** : `pip install -r requirements.txt`
  - **Start Command** : `gunicorn app:app --bind 0.0.0.0:$PORT`
  - **Plan** : Free

### 4. Déployer
- Cliquer **Create Web Service**
- Attendre ~2 minutes
- Votre URL : `https://datacollect-inf232.onrender.com`

### 5. Base de données persistante (important !)
Sur le plan gratuit Render, le disque est éphémère.  
Pour persister SQLite, ajouter un **Persistent Disk** :
- Service → Settings → **Add Persistent Disk**
- Mount Path : `/data`
- Dans `app.py`, changer : `DB_PATH = "/data/dataCollect.db"`

---

## API Endpoints

| Méthode | URL | Description |
|---------|-----|-------------|
| GET | `/` | Interface principale |
| POST | `/api/sante` | Ajouter patient |
| GET | `/api/sante/list` | Lister patients |
| GET | `/api/sante/analyse` | Analyser données santé |
| POST | `/api/agriculture` | Ajouter parcelle |
| GET | `/api/agriculture/list` | Lister parcelles |
| GET | `/api/agriculture/analyse` | Analyser données agricoles |
| POST | `/api/education` | Ajouter étudiant |
| GET | `/api/education/list` | Lister étudiants |
| GET | `/api/education/analyse` | Analyser données éducation |
| GET | `/api/counts` | Compteurs des 3 domaines |

---

## Statistiques calculées
- Moyenne, Médiane, Mode
- Écart-type, Variance
- Quartiles Q1, Q3
- Coefficient de variation (CV)
- Tableaux de fréquences (variables qualitatives)
