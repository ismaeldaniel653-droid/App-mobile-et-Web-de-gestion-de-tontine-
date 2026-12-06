import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../api/client_api.dart';
import '../api/cache_lecture_seule.dart';
import '../application/theme_vakoa.dart';

class EcranDetailTontine extends ConsumerStatefulWidget {
  const EcranDetailTontine({required this.identifiant, this.nom, super.key});

  final int identifiant;
  final String? nom;

  @override
  ConsumerState<EcranDetailTontine> createState() => _EcranDetailTontineState();
}

class _EcranDetailTontineState extends ConsumerState<EcranDetailTontine> {
  late Future<Map<String, dynamic>> _chargement;
  bool _horsLigne = false;

  @override
  void initState() {
    super.initState();
    _chargement = _chargerDetail();
  }

  Future<Map<String, dynamic>> _chargerDetail() async {
    try {
      final reponse = await ref
          .read(clientApiProvider)
          .dio
          .get<Map<String, dynamic>>('tontines/${widget.identifiant}/');
      if (reponse.data == null) {
        throw const FormatException('Le serveur a renvoyé un détail invalide.');
      }
      await ref
          .read(cacheLectureSeuleProvider)
          .enregistrerDetailTontine(widget.identifiant, reponse.data!);
      _horsLigne = false;
      return reponse.data!;
    } on DioException catch (erreur) {
      if (erreur.response != null) rethrow;
      final detail = await ref
          .read(cacheLectureSeuleProvider)
          .lireDetailTontine(widget.identifiant);
      if (detail == null) rethrow;
      _horsLigne = true;
      return detail;
    }
  }

  String _formaterMontant(dynamic valeur) {
    final montant = valeur is num
        ? valeur.toInt()
        : int.tryParse('$valeur') ?? 0;
    final chiffres = montant.toString();
    final resultat = StringBuffer();
    for (var index = 0; index < chiffres.length; index++) {
      if (index > 0 && (chiffres.length - index) % 3 == 0) resultat.write(' ');
      resultat.write(chiffres[index]);
    }
    return '$resultat FCFA';
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          tooltip: 'Retour aux tontines',
          onPressed: () => context.pop(),
          icon: const Icon(Icons.arrow_back),
        ),
        title: Text(widget.nom ?? 'Détail de la tontine'),
      ),
      body: SafeArea(
        child: FutureBuilder<Map<String, dynamic>>(
          future: _chargement,
          builder: (context, instantane) {
            if (instantane.connectionState == ConnectionState.waiting) {
              return const Center(child: CircularProgressIndicator());
            }
            if (instantane.hasError) {
              final erreur = instantane.error;
              final sessionExpiree =
                  erreur is DioException && erreur.response?.statusCode == 401;
              return Center(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        sessionExpiree
                            ? 'Votre session a expiré.'
                            : 'Impossible de charger cette tontine.',
                        textAlign: TextAlign.center,
                      ),
                      const SizedBox(height: 16),
                      FilledButton(
                        onPressed: sessionExpiree
                            ? () => context.go('/connexion')
                            : () => setState(
                                () => _chargement = _chargerDetail(),
                              ),
                        child: Text(
                          sessionExpiree ? 'Se reconnecter' : 'Réessayer',
                        ),
                      ),
                    ],
                  ),
                ),
              );
            }
            return _contenu(context, instantane.data!, theme);
          },
        ),
      ),
    );
  }

  Widget _contenu(
    BuildContext context,
    Map<String, dynamic> detail,
    ThemeData theme,
  ) {
    final cycle = detail['cycle_actuel'] is Map
        ? Map<String, dynamic>.from(detail['cycle_actuel'] as Map)
        : null;
    final membres = (detail['membres'] as List? ?? const [])
        .whereType<Map>()
        .map((membre) => Map<String, dynamic>.from(membre))
        .toList(growable: false);
    final montantEncaisse = cycle?['montant_encaisse'] ?? 0;
    final montantAttendu = cycle?['montant_a_verser'] ?? 0;
    final progress = montantAttendu is num && montantAttendu > 0
        ? (montantEncaisse is num ? montantEncaisse / montantAttendu : 0.0)
              .clamp(0.0, 1.0)
        : 0.0;
    final beneficiaire = cycle?['beneficiaire'] is Map
        ? Map<String, dynamic>.from(cycle!['beneficiaire'] as Map)
        : null;
    final role = detail['role_utilisateur']?.toString();

    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
      children: [
        if (_horsLigne) ...[
          const Card(
            child: Padding(
              padding: EdgeInsets.all(12),
              child: Row(
                children: [
                  Icon(Icons.cloud_off_outlined),
                  SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      'Hors ligne : détail enregistré en lecture seule.',
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
        ],
        if (!_horsLigne && role == 'president') ...[
          SizedBox(
            width: double.infinity,
            child: OutlinedButton.icon(
              onPressed: () =>
                  context.push('/tontines/${widget.identifiant}/membres'),
              icon: const Icon(Icons.group_add_outlined),
              label: const Text('Membres et invitations'),
            ),
          ),
          const SizedBox(height: 12),
        ],
        if (!_horsLigne && (role == 'tresorier' || role == 'membre')) ...[
          Row(
            children: [
              if (role == 'tresorier')
                Expanded(
                  child: FilledButton.icon(
                    onPressed: () => context.push(
                      '/tontines/${widget.identifiant}/encaissement',
                    ),
                    icon: const Icon(Icons.payments_outlined),
                    label: const Text('Encaisser'),
                  ),
                ),
              if (role == 'tresorier') const SizedBox(width: 10),
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: () => context.push(
                    '/tontines/${widget.identifiant}/verifier-recu',
                  ),
                  icon: const Icon(Icons.verified_outlined),
                  label: const Text('Vérifier reçu'),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          if (role == 'tresorier')
            SizedBox(
              width: double.infinity,
              child: OutlinedButton.icon(
                onPressed: () => context.push(
                  '/tontines/${widget.identifiant}/declarer-defaut',
                ),
                icon: const Icon(Icons.report_problem_outlined),
                label: const Text('Déclarer un défaut'),
              ),
            ),
          if (role == 'tresorier') const SizedBox(height: 12),
        ],
        Card(
          child: Padding(
            padding: const EdgeInsets.all(18),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      cycle == null
                          ? 'Aucun cycle actif'
                          : 'Cycle ${cycle['numero']}',
                      style: theme.textTheme.titleSmall?.copyWith(
                        color: Colors.white70,
                      ),
                    ),
                    Text(
                      'Réserve : ${_formaterMontant(detail['caisse_reserve'])}',
                      style: theme.textTheme.labelSmall?.copyWith(
                        color: theme.colorScheme.primary,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Text(
                  '${_formaterMontant(montantEncaisse)} / ${_formaterMontant(montantAttendu)}',
                  style: theme.textTheme.titleLarge?.copyWith(
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 12),
                ClipRRect(
                  borderRadius: BorderRadius.circular(8),
                  child: LinearProgressIndicator(
                    value: progress,
                    minHeight: 7,
                    backgroundColor: couleurBordure,
                  ),
                ),
                if (cycle != null) ...[
                  const SizedBox(height: 10),
                  Text(
                    'Échéance : ${cycle['date_limite'] ?? '—'}',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: Colors.white60,
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            Expanded(
              child: _Indicateur(
                titre: 'Bénéficiaire',
                valeur: beneficiaire?['nom']?.toString() ?? 'À déterminer',
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: _Indicateur(
                titre: 'Membres actifs',
                valeur:
                    '${detail['membres'] is List ? (detail['membres'] as List).length : 0}',
              ),
            ),
          ],
        ),
        const SizedBox(height: 22),
        Text(
          'Cotisations du cycle',
          style: theme.textTheme.titleMedium?.copyWith(
            fontWeight: FontWeight.w700,
          ),
        ),
        const SizedBox(height: 12),
        if (membres.isEmpty)
          const Card(
            child: Padding(
              padding: EdgeInsets.all(18),
              child: Text('Aucun membre actif n’est associé à ce cycle.'),
            ),
          ),
        for (final membre in membres) ...[
          _CarteMembre(membre: membre, formaterMontant: _formaterMontant),
          const SizedBox(height: 8),
        ],
      ],
    );
  }
}

class _Indicateur extends StatelessWidget {
  const _Indicateur({required this.titre, required this.valeur});

  final String titre;
  final String valeur;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          children: [
            Text(
              valeur,
              textAlign: TextAlign.center,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: theme.textTheme.titleSmall?.copyWith(
                color: theme.colorScheme.primary,
                fontWeight: FontWeight.w700,
              ),
            ),
            const SizedBox(height: 5),
            Text(
              titre,
              textAlign: TextAlign.center,
              style: theme.textTheme.labelSmall?.copyWith(
                color: Colors.white60,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _CarteMembre extends StatelessWidget {
  const _CarteMembre({required this.membre, required this.formaterMontant});

  final Map<String, dynamic> membre;
  final String Function(dynamic) formaterMontant;

  @override
  Widget build(BuildContext context) {
    final statut = membre['statut_cotisation']?.toString() ?? 'inconnu';
    final couleur = switch (statut) {
      'paye' => Colors.greenAccent,
      'partiel' => Colors.orangeAccent,
      'en_retard' || 'absent' => Colors.redAccent,
      _ => Colors.white60,
    };
    final nom = membre['nom']?.toString() ?? 'Membre';
    final initiales = nom
        .split(RegExp(r'\s+'))
        .where((mot) => mot.isNotEmpty)
        .take(2)
        .map((mot) => mot[0].toUpperCase())
        .join();

    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        child: Row(
          children: [
            CircleAvatar(
              radius: 17,
              backgroundColor: couleurSurface,
              child: Text(
                initiales.isEmpty ? '?' : initiales,
                style: TextStyle(
                  color: Theme.of(context).colorScheme.primary,
                  fontSize: 12,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
            const SizedBox(width: 11),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(nom, style: Theme.of(context).textTheme.bodyMedium),
                  const SizedBox(height: 3),
                  Text(
                    '${formaterMontant(membre['montant_paye'])} / '
                    '${formaterMontant(membre['montant_du'])}',
                    style: Theme.of(context).textTheme.bodySmall
                        ?.copyWith(color: Colors.white60),
                  ),
                ],
              ),
            ),
            Text(
              statut.replaceAll('_', ' '),
              style: Theme.of(context).textTheme.labelSmall
                  ?.copyWith(color: couleur, fontWeight: FontWeight.w700),
            ),
          ],
        ),
      ),
    );
  }
}
