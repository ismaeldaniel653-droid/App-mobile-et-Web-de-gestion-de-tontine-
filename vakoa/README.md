# Vakoa Mobile

Application Flutter orientée Android 8.0 et plus. Le socle utilise Riverpod pour
l’injection des dépendances, Dio pour l’API, Flutter Secure Storage pour les jetons
JWT, GoRouter pour la navigation et une palette personnalisable enregistrée localement.

## Configuration et lancement

Depuis ce dossier, installe les dépendances puis lance l’application sur un émulateur Android :

```shell
flutter pub get
flutter run --dart-define=VAKOA_API_BASE_URL=http://10.0.2.2:8000/api/
```

`10.0.2.2` permet à l’émulateur Android d’accéder au serveur Django local. Le trafic
HTTP n’est permis que dans les builds debug ; les builds de production exigent une URL
HTTPS, a fournir avec `VAKOA_API_BASE_URL`.

## Verification

```shell
flutter analyze
flutter test
```

Le parcours OTP utilise `/api/auth/demander-code/` et `/api/auth/verifier-code/`,
enregistre le consentement `v1` et conserve les jetons dans le stockage sécurisé.
Le tableau de bord mobile charge la liste et les détails via `/api/tontines/`.
Il permet aussi de créer une tontine, de saisir un jeton d’invitation, de gérer les
membres et les rôles en tant que président, d’enregistrer un paiement, de vérifier un
reçu et de déclarer un défaut.

La liste et les détails consultés récemment sont conservés dans le stockage sécurisé
Android, séparément par utilisateur. Hors ligne, ces données sont en lecture seule et
les actions financières ou de gestion sont masquées. Les invitations peuvent être
partagées sous forme de lien Web en configurant
`--dart-define=VAKOA_LIEN_WEB=https://votre-site.example`; sans cette valeur, l’app
partage le jeton à saisir dans l’écran « Rejoindre une tontine ».

Les notifications Push Firebase ne sont pas encore activées : elles nécessitent un
projet Firebase Android et une configuration serveur pour l’enregistrement des
appareils.

L’identifiant Android `com.example.vakoa` est encore celui du projet généré ; le remplacer
par l’identifiant de publication choisi avant de distribuer l’application.
