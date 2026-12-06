import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../api/stockage_jetons.dart';
import '../ecrans/ecran_accueil.dart';
import '../ecrans/ecran_connexion.dart';
import '../ecrans/ecran_creation_tontine.dart';
import '../ecrans/ecran_gestion_membres.dart';
import '../ecrans/ecran_detail_tontine.dart';
import '../ecrans/ecran_personnalisation.dart';
import '../ecrans/ecran_rejoindre_tontine.dart';
import '../ecrans/ecran_saisir_invitation.dart';
import '../ecrans/ecran_tontines.dart';
import '../ecrans/ecran_encaissement.dart';
import '../ecrans/ecran_verifier_recu.dart';
import '../ecrans/ecran_declarer_defaut.dart';

final routeurVakoaProvider = Provider<GoRouter>((ref) {
  final stockage = ref.watch(stockageJetonsProvider);
  final routeur = GoRouter(
    redirect: (context, state) async {
      final jeton = await stockage.lireJetonAcces();
      final estConnecte = jeton != null && jeton.isNotEmpty;
      final emplacement = state.matchedLocation;

      if (estConnecte && (emplacement == '/' || emplacement == '/connexion')) {
        return '/tableau';
      }
      if (!estConnecte &&
          (emplacement.startsWith('/tableau') ||
              emplacement.startsWith('/tontines/'))) {
        return '/connexion';
      }
      return null;
    },
    routes: [
      GoRoute(
        path: '/',
        name: 'accueil',
        builder: (context, state) => const EcranAccueil(),
      ),
      GoRoute(
        path: '/personnalisation',
        name: 'personnalisation',
        builder: (context, state) => const EcranPersonnalisation(),
      ),
      GoRoute(
        path: '/connexion',
        name: 'connexion',
        builder: (context, state) => EcranConnexion(
          jetonInvitation: state.uri.queryParameters['invitation'],
        ),
      ),
      GoRoute(
        path: '/tableau',
        name: 'tableau',
        builder: (context, state) => const EcranTontines(),
      ),
      GoRoute(
        path: '/invitation',
        name: 'saisir_invitation',
        builder: (context, state) => const EcranSaisirInvitation(),
      ),
      GoRoute(
        path: '/invitation/:jeton',
        name: 'rejoindre_tontine',
        builder: (context, state) =>
            EcranRejoindreTontine(jeton: state.pathParameters['jeton'] ?? ''),
      ),
      GoRoute(
        path: '/tontines/nouvelle',
        name: 'creation_tontine',
        builder: (context, state) => const EcranCreationTontine(),
      ),
      GoRoute(
        path: '/tontines/:identifiant/membres',
        name: 'gestion_membres',
        builder: (context, state) {
          final identifiant = int.tryParse(
            state.pathParameters['identifiant'] ?? '',
          );
          if (identifiant == null || identifiant <= 0) {
            return const Scaffold(
              body: Center(child: Text('Identifiant de tontine invalide.')),
            );
          }
          return EcranGestionMembres(identifiantTontine: identifiant);
        },
      ),
      GoRoute(
        path: '/tontines/:identifiant',
        name: 'detail_tontine',
        builder: (context, state) {
          final identifiant = int.tryParse(
            state.pathParameters['identifiant'] ?? '',
          );
          if (identifiant == null || identifiant <= 0) {
            return const Scaffold(
              body: Center(child: Text('Identifiant de tontine invalide.')),
            );
          }
          final nom = state.extra;
          return EcranDetailTontine(
            identifiant: identifiant,
            nom: nom is String ? nom : null,
          );
        },
      ),
      GoRoute(
        path: '/tontines/:identifiant/encaissement',
        name: 'encaissement',
        builder: (context, state) {
          final identifiant = int.tryParse(
            state.pathParameters['identifiant'] ?? '',
          );
          if (identifiant == null || identifiant <= 0) {
            return const Scaffold(
              body: Center(child: Text('Identifiant de tontine invalide.')),
            );
          }
          return EcranEncaissement(identifiantTontine: identifiant);
        },
      ),
      GoRoute(
        path: '/tontines/:identifiant/verifier-recu',
        name: 'verifier_recu',
        builder: (context, state) {
          final identifiant = int.tryParse(
            state.pathParameters['identifiant'] ?? '',
          );
          if (identifiant == null || identifiant <= 0) {
            return const Scaffold(
              body: Center(child: Text('Identifiant de tontine invalide.')),
            );
          }
          return EcranVerifierRecu(identifiantTontine: identifiant);
        },
      ),
      GoRoute(
        path: '/tontines/:identifiant/declarer-defaut',
        name: 'declarer_defaut',
        builder: (context, state) {
          final identifiant = int.tryParse(
            state.pathParameters['identifiant'] ?? '',
          );
          if (identifiant == null || identifiant <= 0) {
            return const Scaffold(
              body: Center(child: Text('Identifiant de tontine invalide.')),
            );
          }
          return EcranDeclarerDefaut(identifiantTontine: identifiant);
        },
      ),
    ],
    errorBuilder: (context, state) => const Scaffold(
      body: Center(child: Text('Cette page est introuvable.')),
    ),
  );
  ref.onDispose(routeur.dispose);
  return routeur;
});
