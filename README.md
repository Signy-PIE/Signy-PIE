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
cd backend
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

```

### Docker

Depuis la racine du projet, place-toi dans `backend` une seule fois :

```sh
cd backend
docker compose up --build   # Démarrer tous les services
docker compose down         # Arrêter
docker compose logs -f      # Logs en temps réel
docker compose exec db psql -U signy -d signy  # Inspecter PostgreSQL
```

---

## Déploiement backend en production

Le fichier `docker-compose.prod.yml` se lance depuis la racine du dépôt. Il démarre PostgreSQL, l'API FastAPI et Caddy ; Caddy obtient automatiquement les certificats HTTPS pour `api.signy.site`. Le backend n'est pas publié directement sur l'hôte et PostgreSQL n'écoute que sur `127.0.0.1:5432`.

Avant le premier démarrage, crée `backend/.env` à partir de [backend/.env.example](backend/.env.example) et définis `DB_PASSWORD`, `AUTH_SECRET` et `ALLOWED_ORIGINS`. Ne versionne jamais `backend/.env`. La production doit utiliser des secrets distincts générés aléatoirement et des cookies sécurisés (`AUTH_COOKIE_SECURE=true`).

```sh
docker compose --env-file backend/.env -f docker-compose.prod.yml config --quiet
docker compose --env-file backend/.env -f docker-compose.prod.yml up -d --build
docker compose --env-file backend/.env -f docker-compose.prod.yml logs -f backend
```

Au démarrage, l'application crée les tables SQLAlchemy absentes et synchronise les données initiales. Le dépôt ne contient pas de système de migrations : les changements de schéma sur une base déjà créée nécessiteront une migration dédiée.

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
- **Modèle** : `export_modele/P4-SC4L.onnx` ; labels et standardisation dans `export_modele/metadata.json`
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

`group_id` est une clé étrangère : un mot appartient à un seul groupe partagé, ou à aucun s'il est seul.

Les `int[]` contiennent des IDs. SQLite n'ayant pas de type tableau, ils y sont stockés en JSON. La base ne vérifie pas que ces IDs existent : en supprimant une leçon ou un mot, retire aussi son ID des listes.

---

## Données de seed

Le seeding est exécuté automatiquement au démarrage de l'API, après la création des tables. `sync_words` synchronise les mots depuis `backend/services/words_data.py`; leurs IDs sont générés par la base et ne sont pas définis dans le seed. `seed_database` synchronise les leçons déclarées dans `LESSONS` et les groupes de plusieurs mots déclarés dans `WORD_GROUPS`. Les groupes non déclarés sont retirés, les comptes existants sont conservés lors d'une synchronisation normale et aucun compte de démonstration n'est créé.

Les mots seuls n'ont pas de groupe et sont évalués directement par l'API. Pour ajouter du vocabulaire, ajoutez le mot dans `WORDS`, puis son ID dans une leçon. Ajoutez-le à `WORD_GROUPS` seulement s'il partage le même signe qu'un autre mot. Les vidéos sont hébergées par LSF Dico et Elix ; l'API renvoie `/videos/{id}.mp4`, qui redirige vers le fichier externe.

**Leçons :**

| ID  | Titre                                           | Mots                                                                                          |
| --- | ----------------------------------------------- | --------------------------------------------------------------------------------------------- |
| 1   | Bonjour ! — Saluer et être poli                | Bonjour, Salut, Au revoir, Merci, S'il te plaît, Oui, Non                                    |
| 2   | Bonjour ! — Gérer l'échange en LSF              | Encore, Comprendre, Répéter, Lentement, Signer, Parler, Pardon                                |
| 3   | Moi, toi, nous — Pronoms et identité            | Moi, Toi, Lui/Elle, Nous, Vous, Nom, Prénom, Âge                                              |
| 4   | Moi, toi, nous — Personnes et présentation      | Personne, Homme, Femme, Enfant, Être, S'appeler, Habiter, Venir                               |
| 5   | D'où viens-tu ? — Pays, villes et repères       | France, Ville, Pays, Ici, Là-bas, Où, Chez, Maison                                            |
| 6   | D'où viens-tu ? — Logement et déplacements      | Appartement, Vivre, Habiter, Venir, Partir, Arriver, Paris                                   |

**Groupes de mots (`word_groups`) :**

| trueLabel      | Mots           |
| -------------- | -------------- |
| `bonjour/merci` | Bonjour, Merci |

---

## Structure du projet

```text
Signy-PIE/
├── package.json                # Monorepo root
├── backend/
│   ├── docker-compose.yml      # PostgreSQL + Backend + pgAdmin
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
