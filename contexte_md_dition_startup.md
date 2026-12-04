# CONTEXTE.md – Projet Vakoa (Architecture & Règles Produit Startup)

## 1. Vision produit en 5 lignes
**Vakoa** est l'infrastructure de confiance (SaaS / FinTech) des tontines (*njangi*) et associations d'épargne en Afrique centrale et dans la diaspora, disponible sur **Android (Flutter)** et **Web PWA (React)**.
Elle remplace le cahier papier : cotisations, tours de rôle, mains multiples, enchères, pénalités et rappels automatisés.
**Phase 1 (MVP Commercial) : suivi, organisation et traçabilité uniquement.** La plateforme ne détient ni ne transfère les fonds des membres (pas d'agrément d'établissement de paiement requis au lancement).
Le trésorier enregistre les paiements encaissés hors plateforme (espèces, Mobile Money, virement).
**Avantages compétitifs (Moat) :** le **reçu horodaté vérifiable**, la **couverture collective automatisée des défaillances** (avec caisse de réserve) et la **monétisation SaaS Freemium / Pro**.

## 2. Stack technique (Scalable, Rapide & Frugale)
- **Backend :** Python, Django, Django REST Framework, SimpleJWT, drf-spectacular (OpenAPI / Swagger)
- **Base de données :** PostgreSQL (via `docker-compose`, montants entiers)
- **Asynchrone & Planification :** Celery + Redis (rappels, pénalités, envoi de reçus)
- **Qualité & CI :** pytest + pytest-django + freezegun
- **Application Mobile :** Flutter (Android 8+, Riverpod, dio) — optimisée pour l'usage terrain, les notifications push et le cache hors-ligne.
- **Application Web (PWA) :** React + Vite (Tailwind CSS, TanStack Query, React Router) — chargement quasi instantané (< 1s) sur mobile 3G/4G pour les liens d'invitation WhatsApp, la vérification de reçus et les tableaux de bord sur ordinateur.
- **Cibles v1 :** Android et navigateurs modernes (iOS reporté en v1.5 après traction commerciale).

## 3. Conventions d'ingénierie (IMPORTANT : tout en français)
- **Tous les noms du code sont en français, sans accents** : modèles, champs, fonctions, variables, applications, routes, composants. Exemples : `Cotisation`, `montant_du`, `calculer_solde`, `/api/paiements/`, `EcranConnexion.jsx`.
- Les mots imposés par les frameworks restent en anglais (`models`, `queryset`, `serializer`, `viewset`, `migration`, `test_`, `useState`, `useEffect`, `Widget`, `build`).
- Les commentaires, docstrings et messages d'erreur API destinés aux utilisateurs sont en français clair.
- Ne jamais mélanger deux langues pour un même concept (pas de `Payment` et `paiement`).
- Une application Django par domaine métier. Toute la logique métier vit dans des fichiers `services.py`, jamais dans les vues ni dans les modèles.
- Les fonctions de calcul financier sont **pures** (sans accès à la base de données) pour garantir une testabilité à 100 % et un audit facile.
- Chaque fonctionnalité livrée = code propre + tests unitaires et d'intégration + documentation Swagger à jour.

## 4. Vocabulaire métier et modèle de données
| Concept métier | Nom dans le code |
|---|---|
| utilisateur | `Utilisateur` |
| code SMS / OTP | `CodeOtp` |
| consentement RGPD / loi locale | `Consentement` |
| tontine / association | `Tontine` (avec `offre` : `freemium` ou `pro`, `quota_sms_mensuel`) |
| membre d'une tontine | `Adhesion` (rôles : `president`, `tresorier`, `membre`) |
| main (part d'un membre) | `mains` (champ entier de `Adhesion`) |
| lien d'invitation sécurisé | `Invitation` |
| cycle / tour de cotisation | `Cycle` |
| cotisation due par un membre | `Cotisation` |
| paiement enregistré | `Paiement` |
| pénalité de retard/absence | `Penalite` |
| défaut / trou de caisse | `Defaut` |
| part de couverture d'un membre | `RepartitionDefaut` |
| mouvement de la caisse de réserve | `MouvementReserve` |
| journal d'audit inaltérable | `JournalAudit` |
| contestation d'une écriture | `Contestation` |
| notification (Push / SMS / WhatsApp) | `Notification` |
| mode de passage | `mode_passage` : `ordre_fixe` ou `encheres` |
| statuts d'une cotisation | `paye`, `partiel`, `en_retard`, `absent` |
| mode de répartition d'un défaut | `egal` ou `selon_mains` |

## 5. Règles métier et produit NON NÉGOCIABLES
1. **Montants en entiers (FCFA)** : jamais de `float` ni de `Decimal` pour l'argent.
2. **Montant dû par cycle = `mains` du membre × `montant_cotisation` de la tontine**, plus la pénalité éventuelle du cycle précédent. Cette formule vit dans UNE seule fonction pure, `calculer_montant_du`, jamais dupliquée.
3. **Inaltérabilité comptable :** aucune écriture financière n'est supprimée ni modifiée. Un paiement se corrige uniquement par une écriture inverse d'annulation (`annulation_de` pointe vers le paiement annulé) avec motif et auteur.
4. **Solde calculé dynamiquement :** le solde d'un membre se calcule (`calculer_solde`) à partir des cotisations, paiements et pénalités. Jamais un champ modifiable en base.
5. **Pénalités figées :** chaque pénalité conserve une copie JSON de la règle appliquée (`regle_appliquee`) au moment du calcul. Modifier le barème d'une tontine ne réécrit jamais le passé.
6. **Contrôle strict des mains :** un membre ne peut pas être bénéficiaire plus souvent que son nombre de mains (contrainte appliquée en base de données, pas uniquement dans l'API).
7. **Mode `ordre_fixe` vs `encheres` :** en `ordre_fixe`, le bénéficiaire suit l'ordre verrouillé ; en `encheres`, le bénéficiaire est le gagnant et `montant_offert` / `interet_distribue` portent le résultat. Un cycle ne peut pas cumuler les deux modes.
8. **Isolation stricte (Multi-tenant) :** un utilisateur n'accède qu'aux tontines dont il est membre actif. Contrôle systématique côté serveur sur chaque requête.
9. **Traçabilité complète :** chaque écriture financière enregistre l'auteur (`enregistre_par`), l'horodatage et génère une entrée dans `JournalAudit`.
10. **Authentification OTP sécurisée :** code haché en base, expiration 5 minutes, 5 essais maximum, limitation de débit (rate limiting) par numéro et par IP.
11. **Reçu vérifiable (Preuve de confiance) :** chaque paiement génère un `code_verification` de 6 caractères calculé via HMAC-SHA256 de `identifiant|montant|horodatage` avec une clé secrète serveur.
12. **Couverture collective des défaillances :** calcul automatique du montant manquant ; ponction prioritaire de la caisse de réserve ; répartition du reliquat entre les membres restants (`egal` ou `selon_mains`) sans perte d'arrondi.
13. **Caisse de réserve plafonnée :** plafonnée par défaut à un cycle complet ; toute sortie (`ponction`) exige la double validation du `president` ET du `tresorier`, avec motif obligatoire.
14. **Gouvernance des données personnelles :** minimisation (aucune pièce d'identité, photo ni donnée bancaire collectée en v1) ; consentement explicite horodaté et versionné (`Consentement`).
15. **Maîtrise des coûts télécoms et monétisation SaaS :**
    - Offre `freemium` : limitée à **10 membres maximum** par tontine, notifications Push uniquement.
    - Offre `pro` : membres illimités, caisse de réserve avancée, exports comptables certifiés (PDF/CSV) et quota mensuel de SMS critiques.
    - Notifications : Push (FCM) gratuit par défaut ; SMS / WhatsApp réservés aux échéances critiques et confirmations de paiement, décomptés du quota de la tontine avec enregistrement du coût estimé (`cout_estime`).

## 6. Hors périmètre v1 (Backlog v2 — ne PAS coder maintenant)
Encaissement direct MTN MoMo / Orange Money, comptes séquestres Microfinance (EMF), épargne libre et crédit interne, garants, score de fiabilité inter-tontines, interface graphique d'enchères en direct (le modèle de données existe déjà en v1), saisie hors-ligne avec synchronisation de conflits, application iOS.

## 7. Architecture du monorepo / dépôt
```
vakoa/
├── backend/              # API Django + DRF + Celery
│   ├── config/
│   │   ├── settings/
│   │   │   ├── base.py
│   │   │   ├── dev.py
│   │   │   └── prod.py
│   │   ├── urls.py
│   │   ├── celery.py
│   │   └── wsgi.py
│   ├── apps/
│   │   ├── utilisateurs/ # Utilisateur (téléphone), CodeOtp, Consentement, JWT
│   │   ├── tontines/     # Tontine (freemium/pro), Adhesion, Cycle, Invitation, permissions
│   │   ├── finances/     # Cotisation, Paiement, Penalite, exports comptables, calculs
│   │   ├── couverture/   # Defaut, RepartitionDefaut, MouvementReserve
│   │   ├── notifications/# Notification, passerelles Push/SMS/WhatsApp, quotas, tâches
│   │   └── audit/        # JournalAudit, Contestation
│   ├── tests/
│   │   ├── utilisateurs/ tontines/ finances/ couverture/ notifications/
│   │   └── conftest.py
│   ├── requirements.txt
│   └── pytest.ini
├── web/                  # Application Web PWA légère (React + Vite + Tailwind)
│   ├── public/           # Manifeste PWA, icônes
│   ├── src/
│   │   ├── api/          # Client Axios + intercepteurs JWT
│   │   ├── composants/   # Boutons, cartes, modales réutilisables
│   │   ├── pages/        # Connexion, MesTontines, DetailTontine, Rejoindre, VerifierRecu
│   │   ├── contexte/     # Gestion de session et cache hors-ligne
│   │   └── App.jsx
│   └── package.json
├── mobile/               # Application Android native (Flutter)
│   └── lib/
├── docker-compose.yml    # PostgreSQL + Redis
├── .env.example
├── CONTEXTE.md           # ce fichier
└── PROMPTS.md
```

## 8. Matrice des rôles et permissions
| Action | `president` | `tresorier` | `membre` |
|---|---|---|---|
| Créer / paramétrer la tontine | oui | non | non |
| Gérer l'abonnement (`freemium` / `pro`) | oui | non | non |
| Inviter, gérer les membres et rôles | oui | non | non |
| Enregistrer un paiement | non | oui | non |
| Déclarer une défaillance | non | oui | non |
| Ponctionner la caisse de réserve | accord requis | accord requis | non |
| Exporter les relevés comptables (Pro) | oui | oui | non |
| Consulter soldes, historique et reçus | oui | oui | oui |
| Contester une écriture le concernant | oui | oui | oui |

## 9. Définition de « Prêt pour la Production » (Definition of Done)
- Tous les tests automatisés passent (`pytest`) avec couverture des cas limites financiers et des plafonds Freemium/Pro.
- Les endpoints sont documentés dans Swagger (`/api/docs/`) avec schémas de requête/réponse.
- L'isolation multi-tenant est vérifiée par test (un utilisateur externe reçoit `404` ou `403`).
- Le bundle Web React (`web/`) se charge en moins de 1,5 seconde sur réseau 3G simulé (< 300 Ko gzippé).
- Aucune donnée sensible (OTP, clés API, numéros complets en clair) n'apparaît dans les logs applicatifs.