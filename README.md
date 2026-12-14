# Vakoa

Vakoa aide les groupes de tontine au Cameroun a organiser leurs cotisations et leurs tours. La version 1 suit les paiements effectues hors de l'application ; elle ne detient ni ne transfere d'argent.

## Demarrage local

1. Installer Python 3.13 et copier `.env.example` vers `.env`.
2. Installer les dependances avec `python -m pip install -r requirements.txt`.
3. Demarrer PostgreSQL et Redis avec `docker compose up -d`.
4. Appliquer les migrations avec `python manage.py migrate`.
5. Lancer l'API avec `python manage.py runserver`.

La configuration locale est `config.settings.dev`. La passerelle SMS de developpement affiche un numero masque et le code dans la console ; ne pas l'utiliser en production.
Avec `config.settings.dev`, le code est aussi retourne au navigateur uniquement pour une
requete locale (`127.0.0.1` ou `::1`) ou a l'emulateur Android local (`10.0.2.15` vers
`10.0.2.2`) afin de tester le parcours OTP sans SMS. Ce mode est desactive hors
developpement et ne permet pas de recevoir de vrais messages.

## Verification

Lancer les tests avec `python -m pytest`. La documentation interactive est disponible sur `/api/docs/` et le schema OpenAPI sur `/api/schema/`.

## Application Web

Depuis `web/`, lancer `npm install`, puis `npm run dev`. L'application utilise Vite,
React, Tailwind CSS et le client API configure dans `web/src/api/clientApi.js`.
Copier `web/.env.example` vers `web/.env` pour remplacer l'URL de l'API si necessaire.
Le build de production se lance avec `npm run build`.
Les ecrans `/connexion` et `/rejoindre/:jeton` utilisent les routes OTP et invitation
du backend. Une invitation publique ne divulgue que les informations generales de la tontine.
Le tableau de bord Web est disponible sur `/tableau-de-bord`, `/tontines/nouvelle`
et `/tontines/:id` ; il s'appuie sur les tontines pour lesquelles le compte possede
une adhesion active.
Le tresorier peut y enregistrer les paiements deja encaisses hors application et partager
un recu. Un membre actif peut verifier un code depuis `/verifier-recu`.

La palette Web reprend la maquette Vakoa : fond noir `#000000`, surfaces anthracite
`#141414`, texte clair `#F5F5F5`, texte secondaire `#9A9A9A` et accent or `#F2B705`.

## Production

Utiliser `DJANGO_SETTINGS_MODULE=config.settings.prod`, definir une cle `DJANGO_SECRET_KEY` aleatoire et unique, renseigner `DJANGO_ALLOWED_HOSTS`, les parametres PostgreSQL, Redis et les origines CORS HTTPS. `config.settings.prod` refuse une cle absente ou la valeur d'exemple et active les protections HTTPS. Avant le deploiement, lancer `python manage.py check --deploy` avec les variables de production.

Les throttles DRF utilisent le cache Django. Pour plusieurs processus ou serveurs, configurer un cache partage (Redis ou equivalent) ; le cache local par processus ne fournit pas une limite globale.

## Securite et routes

Le detail des roles, des controles existants et des limites connues est dans [SECURITE.md](SECURITE.md). Les limites OTP combinent le numero de telephone et l'adresse IP ; les comptes suspendus ne peuvent pas obtenir de jetons.