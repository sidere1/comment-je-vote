# Comment je vote ?

Expérimentation pédagogique sur les modes de scrutin, dans le contexte de
l'élection présidentielle française de 2027.

Ce dépôt couvre les phases 3 à 5 : l'architecture technique, la
spécification visuelle et l'implémentation. Les documents de référence
sont les fichiers Markdown à la racine :

- `statement-of-intent.md` — intention et principes du projet (phase 1)
- `content.md` — structure du site et contenus (phase 2)
- `tech_specification.md` — spécification technique (phase 3)
- `visual_spec.md` — spécification visuelle et UX (phase 4)

## Stack

- Python 3.12 + Django 5.2 LTS
- PostgreSQL 16
- Moteur de dépouillement en pur Python (indépendant de Django)
- pytest / pytest-django / hypothesis / model-bakery

## Démarrage (développement local)

Prérequis : Python 3.12, Docker.

```bash
# Base de données PostgreSQL
docker compose up -d db

# Environnement virtuel
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"

# Migrations et serveur
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

## Tests

```bash
.venv/bin/pytest
```

## Structure

```
config/        # Paramètres Django (base/dev/prod), URLs, WSGI/ASGI
apps/          # Applications Django
  periods/     # Périodes de vote et cycle de vie de publication
  candidates/  # Candidats canoniques et instantanés par période
  participants/# Sessions pseudonymes
  ballots/     # Soumission et validation des bulletins
  counting/    # Configuration des méthodes
  results/     # Calculs et présentation des résultats
  demographics/# Réponses démographiques non reliées
  notifications/# Notification e-mail unique et facultative
  audit/       # Journal d'audit administratif
counting/      # Moteur de dépouillement pur (sans Django)
templates/     # Gabarits FR/EN
static/        # CSS / JS
```

## Abus et mesures de protection

- **Limitation de débit** des soumissions de bulletin via `django-ratelimit`,
  **clé basée sur le participant lié à la session** (jamais l'adresse IP), afin
  de ne pas pénaliser plusieurs personnes partageant un même appareil. Seuil
  configurable via `BALLOT_RATELIMIT_RATE` (défaut : `20/m`).
- **Champ honeypot** invisible sur chaque formulaire de vote : s'il est rempli,
  la soumission est ignorée silencieusement (aucun bulletin ni décompte).
- **Compteurs de surveillance** (sans donnée personnelle) exposés dans
  l'admin (colonnes du changelist des périodes) : honeypots détectés et
  tentatives limitées.


## Tâches planifiées (cron / systemd)

Deux commandes de gestion sont conçues pour être appelées par le planificateur
(par exemple `crontab`, une timer `systemd`, ou le périphérique CI/CD que vous
choisissez) :

```
# Actualiser et publier les résultats (débouché : aucun si entrée inchangée).
* * * * *  cd /chemin/vers/le-projet && .venv/bin/python manage.py recount_periods

# Envoyer les notifications e-mail des périodes publiées et purger les
# demandes expirées. Provider e-mail choisi au déploiement (Phase E).
* * * * *  cd /chemin/vers/le-projet && .venv/bin/python manage.py send_notifications
```

`send_notifications` :

- n'envoie que si la période a déjà des résultats publiés,
- **supprime** immédiatement l'enregistrement après l'envoi (auto-delete),
- en cas d'échec, incrémente `attempt_count` ; après `NOTIFY_MAX_ATTEMPTS`
  (défaut : 5) l'enregistrement est conservé puis purgé après
  `NOTIFY_DELETE_AFTER_DAYS` (défaut : 7 jours),
- décrypte l'adresse uniquement au moment de l'envoi ; l'enregistrement ne
  contient aucun identifiant de participant, de bulletin ou de session.

`--dry-run` affiche combien de demandes seraient envoyées, sans rien écrire ni
envoyer.
