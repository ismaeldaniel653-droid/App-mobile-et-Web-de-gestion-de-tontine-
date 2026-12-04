# PROMPTS.md – Feuille de Route d'Ingénierie MVP Vakoa

## Protocole d'exécution (à appliquer à chaque sprint)

1. Place `CONTEXTE.md` à la racine du dépôt. Démarre chaque session avec l'IA par : *« Lis d'abord CONTEXTE.md. Tous les noms du code sont en français, sans accents. »*
2. **Un prompt à la fois.** Valide chaque brique par les tests avant d'enchaîner sur la suivante.
3. Après chaque génération de code :
   * exécute `pytest` (côté `backend/`) pour valider la non-régression ;
   * vérifie les endpoints dans Swagger (`/api/docs/`) ;
   * relis le code généré pour t'assurer du respect strict des règles financières du §5 de `CONTEXTE.md` ;
   * effectue un commit Git propre : `git add . && git commit -m "feat(domaine): description"`.
4. Termine systématiquement tes prompts par : **« Fournis le code complet, les tests associés et un résumé technique en français. »**
5. Avant chaque mise en production ou bêta test avec des trésoriers pilotes, lance une revue de robustesse avec ce prompt :

```
Audite ce module comme un CTO FinTech : identifie 5 failles potentielles (concurrence,
arrondis, contournement de permissions, fuite de données ou dérive de coûts SMS) et
propose les correctifs avec leurs tests.
```

---

## Sprint 1 – Socle Technique & Authentification (Backend Django)

### Prompt 0 – Initialisation de l'architecture
```
Lis CONTEXTE.md. Crée l'arborescence complète décrite au §7 pour backend/ (dossiers et
fichiers vides avec __init__.py), un .gitignore standard Python/Django/Node/Flutter, un
README.md orienté produit et déploiement, et un backend/requirements.txt avec : django,
djangorestframework, djangorestframework-simplejwt, drf-spectacular, psycopg[binary],
celery, redis, python-dotenv, pytest, pytest-django, freezegun, django-cors-headers.
Ne code aucune logique métier pour l'instant. Noms en français sans accents.
```

### Prompt 1 – Configuration Django, Docker & Documentation API
```
Dans backend/, initialise le projet Django dans config/ avec des settings séparés (base,
dev, prod) lus depuis .env (fournis .env.example). Ajoute un docker-compose.yml à la
racine avec PostgreSQL et Redis. Configure DRF, SimpleJWT, drf-spectacular (Swagger sur
/api/docs/), CORS, pytest.ini et un conftest.py de base. Langue : fr-fr, fuseau :
Africa/Douala.
Ajoute une route GET /api/sante/ qui renvoie {"statut": "ok", "version": "1.0.0"} et son test.
Fournis le code complet, les tests pytest associés et un résumé technique en français.
```

### Prompt 2 – Utilisateurs, OTP SMS & Consentement légal
```
Dans backend/apps/utilisateurs, implémente :
- Utilisateur identifié par le numéro de téléphone (unique, format international E.164),
  avec nom, ville, langue, statut (modèle AUTH_USER_MODEL du projet) ;
- CodeOtp (telephone, code_hash, expiration, tentatives, utilise) ;
- Consentement (utilisateur, type, version_texte, date).
Endpoints : POST /api/auth/demander-code/ et POST /api/auth/verifier-code/ (retourne un JWT
access + refresh, crée le compte si inexistant et enregistre la version du consentement).
Applique les règles §5.10 : code haché, expiration 5 minutes, 5 essais max, limitation de
débit par numéro. Crée une interface PasserelleSms avec PasserelleSmsConsole pour le dev.
Tests : code valide, code invalide, expiré, blocage après 5 essais, anti-spam d'envois.
Fournis le code complet, les tests pytest associés et un résumé technique en français.
```

---

## Sprint 2 – Cœur Métier Tontines & Monétisation Freemium/Pro

### Prompt 3 – Tontines, Rôles, Invitations & Limites Freemium/Pro
```
Dans backend/apps/tontines, crée Tontine (nom, montant_cotisation, frequence,
nombre_mains_total, mode_passage, pourcentage_reserve, date_debut, statut,
regles_penalite en JSON, offre ['freemium', 'pro'], quota_sms_mensuel, cree_par),
Adhesion (utilisateur, tontine, role, mains, statut) et Invitation (jeton, role_propose,
expire_le, usage_unique, utilise_par).
Endpoints : créer une tontine (créateur = president, offre = freemium par défaut), lister
mes tontines, détail, générer un lien d'invitation, rejoindre via lien, modifier le rôle
d'un membre.
Applique la limite Freemium (§5.15) : une tontine freemium est plafonnée à 10 membres actifs
maximum (renvoie une erreur métier explicite invitant à passer en offre Pro au-delà).
Écris une permission DRF réutilisable contrôlant l'isolation (§5.8) et la matrice §8.
Tests : isolation stricte (404), blocage au 11e membre en freemium, passage en pro,
invitation expirée ou déjà consommée.
Fournis le code complet, les tests pytest associés et un résumé technique en français.
```

### Prompt 4 – Cycles, Mains Multiples & Calcul du Montant Dû
```
Dans backend/apps/tontines, crée Cycle (tontine, numero, date_limite, montant_a_verser,
montant_encaisse, beneficiaire nullable, montant_offert, interet_distribue,
regle_penalite_appliquee, statut) et dans backend/apps/finances, Cotisation (cycle,
adhesion, montant_du, montant_paye, statut).
Écris UNE fonction pure calculer_montant_du(mains, montant_cotisation, penalite_reportee)
dans backend/apps/finances/services.py (§5.2).
Écris le service generer_cycles qui génère les cycles et les cotisations de chaque membre.
Ajoute les contraintes d'intégrité en base : un membre ne peut pas être bénéficiaire plus
souvent que son nombre de mains ; un cycle ne peut pas cumuler ordre fixe et enchère (§5.6, §5.7).
Tests : 1 main vs 2 mains, report de pénalité, dépassement du nombre de mains bloqué,
verrouillage de l'ordre après ouverture du premier cycle.
Fournis le code complet, les tests pytest associés et un résumé technique en français.
```

---

## Sprint 3 – Trésorerie, Reçus Vérifiables & Pénalités

### Prompt 5 – Paiements, Reçu Vérifiable & Écriture Inverse
```
Dans backend/apps/finances, crée Paiement (cotisation, montant, mode, reference_transaction,
enregistre_par, date, preuve, code_verification, annulation_de, motif_annulation).
Règles strictes : seul le trésorier saisit un paiement ; toute suppression ou modification
est interdite (dans le modèle et dans l'API) ; une correction crée un paiement négatif
d'annulation référençant l'original (§5.3).
Implémente calculer_code_verification(identifiant, montant, horodatage, cle_secrete) via
HMAC-SHA256 sur 6 caractères (§5.11).
Implémente calculer_solde(adhesion) (§5.4) et la journalisation dans JournalAudit.
Endpoints : enregistrer un paiement, consulter un reçu, vérifier un code (accessible à tout
membre de la tontine), exporter le relevé financier CSV/JSON (réservé à l'offre Pro).
Tests : paiement partiel/complet, annulation par écriture inverse, vérification de code
valide/falsifié, contrôle d'accès export Pro vs Freemium.
Fournis le code complet, les tests pytest associés et un résumé technique en français.
```

### Prompt 6 – Moteur de Pénalités Figées
```
Dans backend/apps/finances, crée Penalite (cotisation, type, montant, regle_appliquee en JSON,
motif, date). Structure JSON de regles_penalite sur Tontine :
{"retard": {"jours_de_grace": 1, "type": "fixe", "montant": 500},
 "absence": {"type": "pourcentage", "valeur": 10}}
Écris les fonctions pures calculer_penalite_retard(...) et calculer_penalite_absence(...),
puis le service idempotent appliquer_penalites(cycle, aujourdhui) qui crée les pénalités
manquantes SANS doublon et copie la règle dans regle_appliquee (§5.5).
Tests paramétrés (minimum 15 cas) : sans retard, dans le délai de grâce, hors délai,
montant fixe vs pourcentage, absence, idempotence (double exécution), modification du
barème après coup sans altérer l'historique, arrondis entiers FCFA.
Fournis le code complet, les tests pytest associés et un résumé technique en français.
```

---

## Sprint 4 – Gestion du Risque (Couverture Collective) & Audit

### Prompt 7 – Défaillance (Trou de Caisse), Couverture & Caisse de Réserve
```
Dans backend/apps/couverture, crée Defaut (cycle, adhesion, montant_manquant, mode_repartition,
statut, date_constat), RepartitionDefaut (defaut, adhesion, montant_du, montant_paye) et
MouvementReserve (tontine, cycle, sens, montant, motif, enregistre_par, date).
Écris les fonctions pures :
- calculer_contribution_reserve(montant_encaisse, pourcentage_reserve) ;
- calculer_couverture(montant_manquant, solde_reserve, membres, mode_repartition) qui puise
  en priorité dans la caisse de réserve puis répartit le solde restant (`egal` ou
  `selon_mains`) en entiers sans perte d'un seul FCFA (§5.12).
Écris le service declarer_defaut (trésorier uniquement). Toute ponction de réserve exige
la double validation président + trésorier avec motif et respecte le plafond (§5.13).
Tests : réserve couvrant 100 %, réserve partielle, répartition égale et au prorata des
mains, gestion du reliquat d'arrondi, refus de sortie sans double validation.
Fournis le code complet, les tests pytest associés et un résumé technique en français.
```

### Prompt 8 – Journal d'Audit & Contestation d'Écriture
```
Dans backend/apps/audit, finalise JournalAudit (utilisateur, action, objet, ancienne_valeur,
nouvelle_valeur, date) alimenté automatiquement par les services financiers.
Crée Contestation (adhesion, type_objet, id_objet, motif, statut, traitee_par, reponse, date) :
un membre ne peut contester qu'une écriture le concernant ; le président ou le trésorier
instruit et clôture la contestation.
Endpoints : créer, lister et traiter une contestation ; consulter le journal d'audit.
Tests : blocage si un membre conteste l'écriture d'un tiers, intégrité de l'écriture
contestée, traçabilité complète dans JournalAudit.
Fournis le code complet, les tests pytest associés et un résumé technique en français.
```

---

## Sprint 5 – Notifications Multicanales & Sécurité Production

### Prompt 9 – Rappels Automatiques, Quotas SMS & Suivi des Coûts
```
Dans backend/apps/notifications, crée Notification (tontine, utilisateur, canal ['push', 'sms',
'whatsapp'], message, statut, cout_estime). Configure Celery + Celery Beat.
Implémente les tâches idempotentes :
- envoyer_rappels_echeance : rappel 2 jours avant échéance (Push gratuit par défaut) ;
- appliquer_penalites_retard : après échéance, déclenche appliquer_penalites ;
- envoyer_confirmation_paiement : envoie le reçu et son code de vérification (utilise un
  SMS si la tontine est en offre Pro avec quota disponible, sinon Push gratuit).
Enregistre systématiquement cout_estime (0 FCFA pour Push, coût unitaire SMS paramétrable
pour SMS) pour suivre la marge unitaire en temps réel (§5.15).
Tests avec freezegun : J-2, J-0, J+1, idempotence, bascule automatique sur Push si quota
SMS épuisé ou offre Freemium.
Fournis le code complet, les tests pytest associés et un résumé technique en français.
```

### Prompt 10 – Audit de Sécurité & Préparation Mise en Production
```
Effectue un audit complet de sécurité et de scalabilité du backend :
1. vérifie la matrice de permissions et l'isolation multi-tenant sur 100 % des routes ;
2. contrôle le rate limiting sur /api/auth/demander-code/ et /api/auth/verifier-code/ ;
3. vérifie qu'aucune donnée sensible n'est écrite dans les journaux (téléphone, codes) ;
4. valide la configuration prod.py (HTTPS strict, HSTS, DEBUG=False, secrets via env) ;
5. enrichis la documentation OpenAPI/Swagger avec exemples de réponses et codes d'erreur.
Liste les vulnérabilités ou manques détectés, puis applique les correctifs avec tests.
```

---

## Sprint 6 – Application Web Rapide (React + Vite + Tailwind CSS)

Transmets à l'IA l'URL de ton API et le schéma JSON Swagger. Tous les noms de fichiers, composants et variables sont en français sans accents (`EcranConnexion.jsx`, `clientApi.js`).

### Prompt W1 – Socle Web React + Vite & Client API JWT
```
Lis CONTEXTE.md. Dans web/, initialise un projet React avec Vite, Tailwind CSS, React Router
et TanStack Query (React Query). Configure un thème FinTech sobre et rassurant (vert
émeraude profond #064e3b, or chaud #b45309, fond clair, typographie ultra-lisible).
Crée web/src/api/clientApi.js avec Axios : ajout automatique du token JWT Access,
rafraîchissement transparent sur erreur 401 via le Refresh Token, et redirection vers
/connexion si expiré. Bundle léger et démarrage instantané. Noms en français sans accents.
```

### Prompt W2 – Connexion OTP, Consentement & Lien d'Invitation WhatsApp
```
Dans web/src/pages/, crée :
- EcranConnexion.jsx : saisie du numéro (+237 par défaut), case de consentement légal
  versionné, saisie du code OTP à 6 chiffres et gestion claire des erreurs ;
- PageRejoindre.jsx (route /rejoindre/:jeton) : page publique ultra-légère permettant de
  prévisualiser la tontine invitante, de s'authentifier par OTP en 30 secondes et de
  rejoindre la tontine directement depuis un lien partagé sur WhatsApp.
Schéma API : [coller le JSON Swagger]
```

### Prompt W3 – Tableau de Bord Tontines & Projection Réunion
```
Dans web/src/pages/, crée :
- MesTontines.jsx : liste des tontines de l'utilisateur avec badge Freemium/Pro, solde net
  et bouton de création d'une nouvelle tontine ;
- DetailTontine.jsx : mise en page responsive (mobile et grand écran pour projection en
  réunion) affichant le cycle en cours, le prochain bénéficiaire, l'état de la caisse de
  réserve, la liste des membres et le tableau des cotisations (payé, partiel, en retard,
  absent). Ajoute un bandeau si le navigateur est hors-ligne.
Schéma API : [coller le JSON Swagger]
```

### Prompt W4 – Parcours Trésorier, Vérification de Reçu & Exports Pro
```
Dans web/src/pages/, crée :
- ModaleEncaissement.jsx (visible uniquement par le trésorier) : sélection du membre,
  montant pré-rempli avec le reste à payer, validation rapide et affichage du reçu
  horodaté avec bouton "Partager sur WhatsApp" (message pré-formaté incluant le code à 6
  caractères) ;
- PageVerifierRecu.jsx (route /verifier-recu) : formulaire simple permettant à tout membre
  de saisir un code de vérification à 6 caractères et de contrôler l'authenticité du reçu ;
- Bouton d'export CSV/PDF sur DetailTontine.jsx (actif pour l'offre Pro, infobulle d'upgrade
  pour l'offre Freemium) et écran de déclaration de défaillance avec simulation de couverture.
```

### Prompt W5 – Configuration PWA Web & Build de Production
```
Configure vite-plugin-pwa dans web/ : manifeste Web App (nom "Vakoa", icônes, couleur
#064e3b), stratégie de mise en cache réseau-d'abord (NetworkFirst) pour les appels API
GET afin de permettre la consultation hors-ligne des derniers soldes consultés, et
optimisation du build statique pour déploiement derrière Nginx.
```

---

## Sprint 7 – Application Mobile Android (Flutter)

### Prompt M1 – Socle Mobile Flutter (Android 8+)
```
Lis CONTEXTE.md. Dans mobile/, crée le projet Flutter ciblant uniquement Android 8+ (pas de
build web ni iOS). Utilise Riverpod pour l'état, dio pour les appels API,
flutter_secure_storage pour les tokens JWT, go_router pour la navigation. Reprends la charte
graphique Vakoa (vert émeraude #064e3b, gros boutons tactiles, textes en français). Crée
client_api.dart avec intercepteur JWT. Poids cible de l'APK < 20 Mo.
```

### Prompt M2 – Écrans Terrain Android & Notifications Push (FCM)
```
Dans mobile/lib/, implémente les écrans natifs Android alignés sur l'API Django :
- ecran_connexion.dart (OTP SMS + consentement) ;
- liste_tontines.dart et detail_tontine.dart avec cache local SQLite/Hive en lecture seule ;
- parcours_tresorier.dart (encaissement en moins de 4 écrans + partage natif WhatsApp) ;
- verifier_recu.dart et declarer_defaut.dart ;
- intégration de Firebase Cloud Messaging (FCM) pour recevoir les rappels gratuits J-2 et
  les confirmations de paiement en temps réel.
```

---

## Sprint 8 – Infrastructure Cloud & Déploiement Production

### Prompt D1 – Déploiement VPS Production (Backend + Web React)
```
Prépare l'infrastructure de production sur serveur Linux (VPS) :
- Dockerfile multi-stage optimisé pour Django (backend/) ;
- build statique optimisé pour l'application Web React (web/dist/) ;
- docker-compose.prod.yml (Django + Gunicorn, PostgreSQL, Redis, Celery worker + beat,
  Nginx servant le frontend React sur / et proxyfiant /api/ vers Django avec SSL Let's Encrypt) ;
- script de sauvegarde quotidienne chiffrée de PostgreSQL et guide d'exploitation en français.
```

---

## Feuille de route de développement (9 à 11 semaines)

| Phase | Sprints | Objectif Produit | Durée cible |
|---|---|---|---|
| **Socle & Auth** | Prompts 0 à 2 | API sécurisée, OTP SMS, consentements | Semaine 1 |
| **Core Tontines & SaaS** | Prompts 3 à 4 | Multi-tontines, règles Freemium/Pro, cycles | Semaines 2–3 |
| **Moteur Financier** | Prompts 5 à 6 | Reçus HMAC, écritures inverses, pénalités | Semaines 4–5 |
| **Confiance & Alertes** | Prompts 7 à 10 | Couverture défauts, audit, Celery, sécurité | Semaines 6–7 |
| **App Web (React PWA)** | Prompts W1 à W5 | Portail ultra-rapide, liens WhatsApp, dashboard | Semaines 8–9 |
| **App Mobile (Flutter)** | Prompts M1 à M2 | APK Android terrain, Push FCM, cache hors-ligne | Semaines 10–11 |
| **Mise en Production** | Prompt D1 | Déploiement VPS, Nginx, SSL et lancement bêta | Semaine 11 |