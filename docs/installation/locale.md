# Installation locale Windows

## Prérequis

- Python 3.12+ (vérifié avec Python 3.14.6)
- Node.js 20+ (vérifié avec Node.js 22.12.0)
- PostgreSQL 17+ (vérifié avec PostgreSQL 17.10)

## Installation rapide

Utilisez les scripts PowerShell fournis :

```powershell
.\scripts\install_backend.ps1
.\scripts\install_frontend.ps1
```

## Installation manuelle

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e .
Copy-Item .env.example .env
```

Renseigner une URL PostgreSQL valide dans `backend/.env` avant d'activer les fonctions qui écrivent en base. Le mot de passe d'exemple doit être remplacé.

### Frontend

```powershell
cd frontend
npm install
Copy-Item .env.example .env
```

## Démarrage

### Scripts PowerShell

```powershell
.\scripts\start_backend.ps1
.\scripts\start_frontend.ps1
```

### Démarrage manuel

**Backend** (dans un terminal) :
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Frontend** (dans un autre terminal) :
```powershell
cd frontend
npm run dev
```

## Arrêt

```powershell
.\scripts\stop_application.ps1
```

## API

- Contrôle de santé : `GET http://127.0.0.1:8000/api/v1/health`
- Documentation interactive : `http://127.0.0.1:8000/docs`
- Frontend : `http://127.0.0.1:5173`

## Configuration PostgreSQL

1. Créer la base de données :
```sql
CREATE DATABASE mikrotik_manager;
CREATE USER mikrotik_manager WITH PASSWORD 'votre_mot_de_passe';
GRANT ALL PRIVILEGES ON DATABASE mikrotik_manager TO mikrotik_manager;
```

2. Mettre à jour `backend/.env` avec les identifiants créés.

## Build de production

```powershell
cd frontend
npm run build
```

Le dossier `dist/` contient les fichiers statiques à déployer sur un serveur web.

## Notes

- Lancer backend et frontend dans des terminaux distincts
- Les journaux vont dans `infrastructure/logs/`
- Les démarrages refusent un port déjà occupé
- Les scripts n'arrêtent aucun processus inconnu
- Aucun Docker n'est utilisé
