# Gestionnaire MikroTik

Application locale de gestion MikroTik, avec backend FastAPI et frontend HTML5/CSS3/JavaScript ES Modules indépendants. Aucun composant Docker n'est utilisé.

## Architecture

- **Backend** : FastAPI avec Python 3.12+
- **Frontend** : HTML5, CSS3, JavaScript ES Modules avec Vite
- **Base de données** : PostgreSQL 17.10
- **Styles** : Tailwind CSS + CSS personnalisé
- **Icônes** : Lucide Icons
- **Graphiques** : ECharts
- **Animations** : GSAP
- **Tableaux** : Tabulator

## Prérequis

- Python 3.12+
- Node.js 20+
- PostgreSQL 17+

## Installation

Voir [Installation locale](docs/installation/locale.md).

## Structure du projet

```
Mikrotik_project/
├── backend/              # API FastAPI
│   ├── app/             # Application code
│   ├── .venv/           # Environnement virtuel Python
│   └── pyproject.toml   # Dépendances Python
├── frontend/            # Frontend HTML5/CSS3/JS
│   ├── src/
│   │   ├── components/  # Composants JS réutilisables
│   │   ├── pages/       # Pages de l'application
│   │   ├── services/    # Services API
│   │   ├── styles/      # Fichiers CSS
│   │   ├── templates/   # Templates HTML séparés
│   │   └── utils/       # Utilitaires JS
│   ├── public/          # Assets statiques
│   └── package.json     # Dépendances npm
├── scripts/             # Scripts PowerShell d'installation/démarrage
└── docs/                # Documentation
```

## Développement

Le frontend est dans `frontend/` et l'API dans `backend/`. PostgreSQL doit être installé et géré par le système hôte.
