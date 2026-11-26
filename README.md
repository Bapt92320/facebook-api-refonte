# My Social Networks API — Refonte des API Facebook

Développement d'un Web Service REST complet dans le cadre de la refonte des services événementiels et communautaires de Facebook (FastAPI + SQLModel / SQLite).

## Documentation de l'API (Postman)
- Documentation en ligne : https://documenter.getpostman.com/view/60283581/2sBYPv5ZQL
- Fichier de collection : disponible à la racine du dépôt (.postman_collection.json).

## Installation et lancement en local
1. Créer et activer l'environnement virtuel : `python -m venv venv` puis `.\venv\Scripts\Activate.ps1`
2. Installer les dépendances : `pip install -r requirements.txt`
3. Lancer le serveur : `uvicorn main:app --reload`
4. Accéder à la documentation interactive Swagger : `http://127.0.0.1:8000/docs`

## Fonctionnalités implémentées (CRUDS)
- 2.1 Utilisateurs : gestion complète avec contrainte d'unicité sur l'adresse email.
- 2.2 Événements : création, gestion des organisateurs/participants et invitation automatique des membres d'un groupe.
- 2.3 Groupes : gestion des groupes publics, privés et secrets, rôles (administrateur / membre) et droits de publication.
- 2.4 Fils de discussion : liés exclusivement à un groupe OU un événement, avec messages et commentaires.
- 2.5 Albums photo : liés à un événement, ajout de photos et commentaires réservés aux participants.
- 2.6 Sondages : création par les organisateurs, questions à choix unique par participant.
- 2.7 Billetterie : réservée aux événements publics, gestion des stocks et limite d'un billet par personne extérieure.
- 2.8 Shopping List : ajout d'articles uniques par événement avec quantité et heure d'arrivée.
- 3. Covoiturage (Bonus) : proposition et recherche de trajets liés à un événement.