# Signy PIE

Signy PIE est une application pédagogique pour apprendre la langue des signes française (LSF). Le projet est découpé en deux parties principales : un frontend Vue 3 / Vite pour l'interface utilisateur, et un backend FastAPI pour l'API, les données et la prédiction IA sur vidéo.

## Vue d'ensemble

L'application propose :

- des leçons interactives pour progresser étape par étape,
- une vidéo de démonstration LSF pour chaque mot,
- un enregistrement vidéo in-app pour s'exercer,
- une route IA qui analyse les points MediaPipe et renvoie une prédiction,
- une validation automatique avec feedback (Bravo / Réessayez).

## Architecture

- **Frontend** : [frontend/](frontend) — Vue 3 + Vite + TypeScript.
- **Backend** : [backend/](backend) — FastAPI, SQLAlchemy, modèle ONNX.
- **Base de données** : SQLite en local si `DATABASE_URL` absent, PostgreSQL via Docker Compose.
- **pgAdmin** : interface graphique PostgreSQL accessible sur `http://localhost:5050`.

Le frontend appelle le backend sur `http://localhost:8000`.

## Prérequis

- Node.js 22.18+ (branche 22) ou 24.11+ et npm. Node.js 24 LTS à jour est recommandé.
- Python 3.12+.
- Docker et Docker Compose (recommandé).

---

## Lancer le projet avec Docker (recommandé)

```sh
docker compose up --build
```

Services exposés :

| Service         | URL                        |
| --------------- | -------------------------- |
| Backend FastAPI | http://localhost:8000      |
| Swagger UI      | http://localhost:8000/docs |
| PostgreSQL      | localhost:5432             |
| pgAdmin         | http://localhost:5050      |

### Connexion pgAdmin

Ouvre http://localhost:5050 puis connecte-toi avec :

- **Email** : `admin@signy.com`
- **Password** : `admin`

Enregistre le serveur PostgreSQL (**Register → Server**) avec :

| Champ    | Valeur                                          |
| -------- | ----------------------------------------------- |
| Host     | `db` _(nom du service Docker, pas `localhost`)_ |
| Port     | `5432`                                          |
| Database | `signy`                                         |
| Username | `signy`                                         |
| Password | `signy`                                         |

---

## Lancer le backend en local (sans Docker)

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Sans `DATABASE_URL`, le backend utilise SQLite (`backend/signy.db`). Les tables et données de seed sont créées automatiquement au démarrage.

## Lancer le frontend en local

```sh
npm install
npm run dev --workspace frontend
# Disponible sur http://localhost:5173
```

L'installation se fait à la racine. ESLint et Prettier y sont centralisés, avec un seul `package-lock.json`.

Les outils JavaScript disposent de dépendances natives pour Linux, Windows et macOS. Le fichier `.npmrc` active leur installation et le verrouillage inclut leurs variantes par plateforme. Chaque machine doit installer ses propres dépendances ; ne partage pas le dossier `node_modules` entre systèmes ou avec WSL.

Si Rolldown signale un binaire manquant sous Windows, récupère le `package-lock.json` à jour, puis lance ces commandes dans PowerShell, depuis la racine :

```powershell
Remove-Item -Recurse -Force node_modules, frontend/node_modules -ErrorAction SilentlyContinue
npm ci --include=optional
npm run dev --workspace frontend
```

Conserve le fichier `package-lock.json` réparé.

---

## Commandes utiles

```bash
# Qualité du code (depuis la racine)
npm run lint
npm run lint:fix
npm run format
npm run format:check

# Frontend
cd frontend
npm run dev       # Dev avec hot-reload
npm run build     # Build de production (dist/)
npm run lint      # ESLint
npm run format    # Prettier

# Backend (dans le venv)
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Docker
docker compose up --build   # Démarrer tous les services
docker compose down         # Arrêter
docker compose logs -f      # Logs en temps réel

# Inspecter PostgreSQL directement
docker compose exec db psql -U signy -d signy
```

---

## API backend

Base URL : `http://localhost:8000`

### Endpoints disponibles

#### Health

| Méthode | Route | Description                   |
| ------- | ----- | ----------------------------- |
| `GET`   | `/`   | Vérification que l'API tourne |

#### Users

| Méthode | Route              | Description                                   |
| ------- | ------------------ | --------------------------------------------- |
| `GET`   | `/users`           | Liste tous les utilisateurs                   |
| `GET`   | `/users/{user_id}` | Détail d'un utilisateur (avec `lessons_done`) |

#### Lessons

| Méthode | Route                  | Description                              |
| ------- | ---------------------- | ---------------------------------------- |
| `GET`   | `/lessons`             | Liste toutes les leçons                  |
| `GET`   | `/lessons/{lesson_id}` | Détail d'une leçon (avec mots et vidéos) |

#### Words

| Méthode | Route              | Description         |
| ------- | ------------------ | ------------------- |
| `GET`   | `/words`           | Liste tous les mots |
| `GET`   | `/words/{word_id}` | Détail d'un mot     |

#### Videos

| Méthode | Route                    | Description                                 |
| ------- | ------------------------ | ------------------------------------------- |
| `GET`   | `/videos`                | Liste toutes les vidéos                     |
| `GET`   | `/videos/{video_id}`     | Détail d'une vidéo (`video_id` = ID du mot) |
| `GET`   | `/videos/{video_id}.mp4` | Redirige vers le fichier vidéo externe      |

#### Word Correspondance

| Méthode | Route                                  | Description                                   |
| ------- | -------------------------------------- | --------------------------------------------- |
| `GET`   | `/word-corespondance`                  | Liste toutes les correspondances signe → mots |
| `GET`   | `/word-corespondance/{id}`             | Détail d'une correspondance                   |
| `GET`   | `/word-corespondance/by-label/{label}` | Recherche par label du modèle                 |

#### IA

| Méthode | Route             | Description                                          |
| ------- | ----------------- | ---------------------------------------------------- |
| `POST`  | `/ai/interrogate` | Analyse les points MediaPipe d'un signe et le valide |

**Paramètres `POST /ai/interrogate` :**

| Paramètre       | Type            | Description                                                                               |
| --------------- | --------------- | ----------------------------------------------------------------------------------------- |
| `video`         | `file`          | Fichier JSON `{points, valid, fps}` (voir [Modèle IA](#modèle-ia)), 10 Mo maximum         |
| `expected_word` | `string` (form) | Mot attendu dans la leçon (ex. `Bonjour`) ; le backend le résout vers son label canonique |

Le backend recherche le mot dans `word_groups` avant de valider la prédiction. Le modèle distingue `bonjour` et `merci`, mais les deux mots sont dans le groupe `bonjour-merci` : reconnaître l'un valide l'autre. Un enregistrement inexploitable (moins de 5 images, aucune main, épaules non visibles) renvoie `400` avec la raison dans `detail`, un fichier trop lourd `413`.

**Réponse 200 :**

```json
{
  "word": "age",
  "confidence": 0.97,
  "label": "age",
  "matched_word_ids": [1],
  "matched_words": ["Âge"],
  "is_valid": true,
  "tested_word": "Âge",
  "message": "Bravo ! Le signe pour 'Âge' a été reconnu avec succès !"
}
```

---

## Modèle IA

- **Dossier** : `backend/ai_model/`, copié tel quel depuis le projet du modèle (seul un import change). Pour mettre à jour le modèle, remplacer ses fichiers.
- **Modèle** : `export_modele/modele_tcn.onnx` ; labels et standardisation dans `export_modele/metadata.json`
- **Prétraitement** : `pretraitement_video.py` découpe le geste, normalise les points par les épaules et les ramène à 90 images
- **Sortie** : un signe parmi 78. Un signe inconnu reçoit quand même l'un de ces noms, et `confidence` n'est pas une probabilité fiable.

**Capture (frontend)** : la caméra filme à 30 images par seconde. Chaque image est analysée par trois modèles MediaPipe (pose, mains, visage), chacun dans son propre web worker (`frontend/src/lib/landmarkWorker.ts`), pendant l'enregistrement. Les points sont assemblés dans `frontend/src/lib/landmarkExtractor.ts`. Un enregistrement dure 10 s au plus. Le JSON envoyé contient :

- `points` : `(T, 96, 3)`, coordonnées x, y, z brutes de MediaPipe, `0, 0, 0` si le point est absent
- `valid` : `(T, 96)`, booléens de présence
- `fps` : nombre d'images réellement analysées par seconde

| Points | Contenu                                |
| ------ | -------------------------------------- |
| 0–20   | Main associée au poignet 15 de la pose |
| 21–41  | Main associée au poignet 16 de la pose |
| 42–74  | Pose (33 points)                       |
| 75–95  | Visage (21 points)                     |

Un ordre différent ne provoque pas d'erreur, seulement de mauvaises prédictions. Les modèles `pose.task`, `hand.task` et `face.task` de `frontend/public/mediapipe/models/` doivent rester ceux de l'entraînement.

La table `word_groups` fait le lien entre les signes prédits par le modèle et les mots de la base. Bonjour et Merci partagent le même signe et le groupe `bonjour-merci`. Lors de l'analyse, le frontend transmet le mot de la leçon dans `expected_word` ; le backend résout ce mot vers son label canonique pour vérifier la prédiction.

---

## Base de données

| Table         | Colonnes                                                                                       |
| ------------- | ---------------------------------------------------------------------------------------------- |
| `users`       | `id`, `nom`, `prenom`, `email`, `password`, `lessons_done` (int[]), `creation_date`, `premium` |
| `lessons`     | `id`, `title`, `words` (int[])                                                                 |
| `words`       | `id`, `word`, `video_url`, `group_id` → `word_groups.id`                                       |
| `word_groups` | `id`, `trueLabel`                                                                              |

`group_id` est une clé étrangère : un mot appartient à un seul groupe, ou à aucun si le modèle IA ne le connaît pas.

Les `int[]` contiennent des IDs. SQLite n'ayant pas de type tableau, ils y sont stockés en JSON. La base ne vérifie pas que ces IDs existent : en supprimant une leçon ou un mot, retire aussi son ID des listes.

---

## Données de seed

Au démarrage, si la base est vide ou désalignée, elle est automatiquement peuplée avec :

**Mots (`words`) :**

| ID  | Mot     |
| --- | ------- |
| 1   | Âge     |
| 2   | Bonjour |
| 4   | Habiter |
| 5   | Non     |
| 6   | Prénom  |
| 7   | Merci   |

**Lexique :** à chaque démarrage, `sync_words` ajoute les mots manquants de `backend/services/words_data.py` et met à jour leurs vidéos, sans toucher aux comptes ni aux leçons. Pour ajouter un mot, il suffit de compléter cette liste. Les vidéos sont hébergées par LSF Dico et Elix ; l'API renvoie `/videos/{id}.mp4`, qui redirige vers le fichier externe.

**Leçons :**

| ID  | Titre                  | Mots           |
| --- | ---------------------- | -------------- |
| 1   | Les salutations        | Bonjour, Merci |
| 2   | Les bases              | Habiter, Non   |
| 3   | Les expressions utiles | Âge, Prénom    |

**Groupes de mots (`word_groups`) :**

| ID  | trueLabel       | Mots (IDs) |
| --- | --------------- | ---------- |
| 1   | `age`           | [1]        |
| 2   | `bonjour-merci` | [2, 7]     |
| 4   | `habiter`       | [4]        |
| 5   | `non`           | [5]        |
| 6   | `prenom`        | [6]        |

**Utilisateurs de test :**

| Nom          | Email               | Premium | Leçons complétées |
| ------------ | ------------------- | ------- | ----------------- |
| Alice Dupont | `alice@example.com` | ✅      | Les salutations   |
| Bob Martin   | `bob@example.com`   | ❌      | aucune            |

---

## Structure du projet

```text
Signy-PIE/
├── docker-compose.yml          # PostgreSQL + Backend + pgAdmin
├── package.json                # Monorepo root
├── backend/
│   ├── main.py                 # Démarrage FastAPI : CORS, seed, montage des routes
│   ├── configs/
│   │   ├── settings.py         # Variables d'environnement (CORS, auth)
│   │   └── database.py         # Connexion DB (SQLite / PostgreSQL) et get_db
│   ├── routes/                 # Un fichier par domaine : auth, users, lessons, words, videos...
│   ├── services/
│   │   ├── ai_service.py       # Lecture de la capture et prédiction
│   │   ├── auth.py             # Mots de passe, sessions, utilisateur courant
│   │   ├── correspondance.py   # Recherche signe → mots
│   │   ├── seed.py             # Données de départ et ajout des mots
│   │   ├── words_data.py       # Mots du lexique et liens vidéo
│   │   └── serializers.py      # Modèles SQLAlchemy → schémas Pydantic
│   ├── models.py               # Modèles SQLAlchemy
│   ├── schemas.py              # Schémas Pydantic
│   ├── tests/                  # Tests pytest
│   ├── ai_model/               # Modèle ONNX, métadonnées et prétraitement
│   ├── requirements.txt
│   └── Dockerfile
└── frontend/
    ├── src/
    │   ├── views/              # Pages : home, lexique, profile
    │   ├── components/         # Composants réutilisables
    │   ├── api/api.ts          # Client HTTP vers le backend
    │   ├── lib/                # Extraction des points MediaPipe
    │   ├── types/              # Types TypeScript
    │   └── router/             # Vue Router
    ├── vite.config.ts
    └── package.json
```

---

## Stack technique

| Couche          | Technologie                                   |
| --------------- | --------------------------------------------- |
| Frontend        | Vue 3, Vite, TypeScript                       |
| Backend         | FastAPI, SQLAlchemy, Pydantic                 |
| IA              | ONNX Runtime, MediaPipe (pose, mains, visage) |
| Base de données | PostgreSQL (prod) / SQLite (dev)              |
| DevOps          | Docker, Docker Compose                        |
| Admin DB        | pgAdmin 4                                     |

---

## Documentation interactive

- **Swagger UI** : http://localhost:8000/docs
- **ReDoc** : http://localhost:8000/redoc
- **Vue 3 Guide** : https://vuejs.org
- **Vite** : https://vitejs.dev
