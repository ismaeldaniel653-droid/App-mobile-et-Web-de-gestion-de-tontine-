# Déploiement gratuit de test Vakoa

Cette configuration est réservée à une démonstration privée, sans argent réel.
Render met son service API gratuit en veille après une période d'inactivité et
Neon peut mettre la base en veille. Le premier chargement peut donc être lent.

## Hébergement retenu

- **API Django** : Render, service Web gratuit.
- **Base PostgreSQL** : Neon, offre gratuite.
- **Web React** : Cloudflare Pages, site statique gratuit.

Render gratuit n'est pas une offre de production et sa base PostgreSQL gratuite
expire après 30 jours. Neon est retenu pour éviter cette expiration automatique.

## 1. Créer la base Neon

1. Créer un compte et un projet PostgreSQL sur [Neon](https://neon.tech/).
2. Garder la chaîne de connexion privée.
3. Noter le nom de la base, l'utilisateur, le mot de passe et l'hôte de connexion.
   Ne pas placer ces valeurs dans Git.

## 2. Créer le site Web Cloudflare Pages

1. Créer un compte sur [Cloudflare](https://dash.cloudflare.com/).
2. Créer un projet Pages connecté au dépôt GitHub.
3. Configurer le répertoire racine à `web`, la commande de build à
   `npm run build` et le répertoire de sortie à `dist`.
4. Ajouter `VITE_API_URL=https://example.invalid/api` comme variable de build
   temporaire et déployer. Le site donnera une origine de la forme
   `https://<projet>.pages.dev`.

## 3. Déployer l'API sur Render

1. Créer un compte sur [Render](https://render.com/).
2. Choisir **New > Blueprint** et connecter le dépôt GitHub Vakoa.
3. Render détecte `render.yaml`. Sélectionner la région et lancer le déploiement.
4. Dans les variables du service, renseigner :
   - `DJANGO_ALLOWED_HOSTS` : le nom d'hôte Render attribué, sans `https://`.
   - `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` et `POSTGRES_HOST` :
     les valeurs du projet Neon.
   - `OTP_TELEPHONES_DEMO` : le ou les numéros de test autorisés au format E.164,
     par exemple `+2376XXXXXXXX`.
   - `CORS_ALLOWED_ORIGINS` : l'origine exacte Cloudflare Pages obtenue à l'étape 2,
     sans chemin ni barre oblique finale.
5. Attendre le succès du déploiement et tester
   `https://<hote-render>/api/sante/`.

Le code OTP est écrit dans les logs Render par la passerelle console. Seuls les
numéros listés dans `OTP_TELEPHONES_DEMO` peuvent demander un code. Aucun SMS ou
WhatsApp n'est envoyé. Ne pas utiliser cette configuration pour un service public.

## 4. Relier le Web à l'API

1. Remplacer la variable de build temporaire `VITE_API_URL` par
   `https://<hote-render>/api`.
2. Relancer le déploiement Pages.
3. Vérifier la connexion OTP, les parcours de tontine et les journaux Render.

Le fichier `web/public/_redirects` configure le repli des routes React vers
`index.html`.

## Limites de la démo

- L'OTP de la démo est visible aux administrateurs dans les logs du serveur.
- L'API gratuite Render peut se mettre en veille et redémarrer.
- La base Neon gratuite a des quotas et peut se mettre en veille.
- Les tâches Celery/Redis et les notifications Push ne sont pas déployées ici.
- Avant tout usage public, remplacer la passerelle console par un fournisseur SMS
  réel, désactiver `OTP_MODE_DEMO`, vérifier la configuration de production et
  mettre en place des sauvegardes.
