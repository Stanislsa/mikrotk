# Architecture initiale

Le dépôt sépare `backend/` (FastAPI, accès système et services métier) de `frontend/` (Vue, TypeScript, Vite). Le navigateur ne communique avec le backend que par HTTP. PostgreSQL est un service système externe configuré par `DATABASE_URL`; aucune base n'est embarquée. Les seules origines CORS permises par défaut sont localhost et 127.0.0.1 sur le port Vite.
