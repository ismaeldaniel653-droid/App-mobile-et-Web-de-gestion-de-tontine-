import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../api/client_api.dart';
import '../api/cache_lecture_seule.dart';
import '../api/stockage_jetons.dart';
import '../application/theme_vakoa.dart';

class EcranTontines extends ConsumerStatefulWidget {
  const EcranTontines({super.key});

  @override
  ConsumerState<EcranTontines> createState() => _EcranTontinesState();
}

class _EcranTontinesState extends ConsumerState<EcranTontines> {
  late Future<List<Map<String, dynamic>>> _chargement;
  bool _horsLigne = false;

  @override
  void initState() {
    super.initState();
    _chargement = _chargerTontines();
  }

  Future<List<Map<String, dynamic>>> _chargerTontines() async {
    try {
      final reponse = await ref
          .read(clientApiProvider)
          .dio
          .get<List<dynamic>>('tontines/');
      final donnees = reponse.data;
      if (donnees == null) {
        throw const FormatException(
          'Le serveur a renvoyé une liste vide invalide.',
        );
      }
      final tontines = donnees
          .map((element) {
            if (element is! Map) {
              throw const FormatException('Une tontine reçue est invalide.');
            }
            return Map<String, dynamic>.from(element);
          })
          .toList(growable: false);
      await ref
          .read(cacheLectureSeuleProvider)
          .enregistrerListeTontines(tontines);
      _horsLigne = false;
      return tontines;
    } on DioException catch (erreur) {
      if (erreur.response != null) rethrow;
      final tontines = await ref
          .read(cacheLectureSeuleProvider)
          .lireListeTontines();
      if (tontines == null) rethrow;
      _horsLigne = true;
      return tontines;
    }
  }

  void _recharger() {
    _horsLigne = false;
    setState(() => _chargement = _chargerTontines());
  }

  Future<void> _deconnecter() async {
    try {
      await ref.read(cacheLectureSeuleProvider).effacerDonneesUtilisateur();
      await ref.read(stockageJetonsProvider).effacerJetons();
      if (mounted) context.go('/');
    } catch (erreur) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Impossible de fermer la session : $erreur')),
      );
    }
  }

  String _formaterMontant(dynamic valeur) {
    final montant = valeur is num
        ? valeur.toInt()
        : int.tryParse('$valeur') ?? 0;
    final chiffres = montant.toString();
    final resultat = StringBuffer();
    for (var index = 0; index < chiffres.length; index++) {
      if (index > 0 && (chiffres.length - index) % 3 == 0) {
        resultat.write(' ');
      }
      resultat.write(chiffres[index]);
    }
    return '$resultat FCFA';
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Mes tontines'),
        actions: [
          if (!_horsLigne)
            IconButton(
              tooltip: 'Rejoindre une tontine',
              onPressed: () => context.push('/invitation'),
              icon: const Icon(Icons.link),
            ),
          if (!_horsLigne)
            IconButton(
              tooltip: 'Créer une tontine',
              onPressed: () => context.push('/tontines/nouvelle'),
              icon: const Icon(Icons.add),
            ),
          IconButton(
            tooltip: 'Déconnexion',
            onPressed: _deconnecter,
            icon: const Icon(Icons.logout),
          ),
        ],
      ),
      body: SafeArea(
        child: RefreshIndicator(
          onRefresh: () async => _recharger(),
          child: FutureBuilder<List<Map<String, dynamic>>>(
            future: _chargement,
            builder: (context, instantane) {
              if (instantane.connectionState == ConnectionState.waiting) {
                return const Center(child: CircularProgressIndicator());
              }
              if (instantane.hasError) {
                final erreur = instantane.error;
                final sessionExpiree =
                    erreur is DioException &&
                    erreur.response?.statusCode == 401;
                return ListView(
                  physics: const AlwaysScrollableScrollPhysics(),
                  padding: const EdgeInsets.all(24),
                  children: [
                    const SizedBox(height: 100),
                    Icon(
                      sessionExpiree ? Icons.lock_outline : Icons.cloud_off,
                      size: 44,
                      color: theme.colorScheme.primary,
                    ),
                    const SizedBox(height: 16),
                    Text(
                      sessionExpiree
                          ? 'Votre session a expiré.'
                          : 'Impossible de charger vos tontines.',
                      textAlign: TextAlign.center,
                      style: theme.textTheme.titleMedium,
                    ),
                    const SizedBox(height: 8),
                    Text(
                      sessionExpiree
                          ? 'Reconnectez-vous pour continuer.'
                          : 'Vérifiez votre connexion puis réessayez.',
                      textAlign: TextAlign.center,
                      style: theme.textTheme.bodyMedium?.copyWith(
                        color: Colors.white60,
                      ),
                    ),
                    const SizedBox(height: 20),
                    FilledButton(
                      onPressed: sessionExpiree
                          ? () => context.go('/connexion')
                          : _recharger,
                      child: Text(
                        sessionExpiree ? 'Se reconnecter' : 'Réessayer',
                      ),
                    ),
                  ],
                );
              }

              final tontines = instantane.data ?? const [];
              if (tontines.isEmpty) {
                return ListView(
                  physics: const AlwaysScrollableScrollPhysics(),
                  padding: const EdgeInsets.all(24),
                  children: [
                    if (_horsLigne) const _BandeauHorsLigne(),
                    const SizedBox(height: 110),
                    Icon(
                      Icons.groups_2_outlined,
                      size: 52,
                      color: theme.colorScheme.primary,
                    ),
                    const SizedBox(height: 16),
                    Text(
                      'Aucune tontine pour le moment',
                      textAlign: TextAlign.center,
                      style: theme.textTheme.titleMedium,
                    ),
                    const SizedBox(height: 8),
                    const Text(
                      'Demandez au président un lien d’invitation pour rejoindre votre groupe.',
                      textAlign: TextAlign.center,
                    ),
                    if (!_horsLigne) ...[
                      const SizedBox(height: 18),
                      FilledButton.icon(
                        onPressed: () => context.push('/tontines/nouvelle'),
                        icon: const Icon(Icons.add),
                        label: const Text('Créer une tontine'),
                      ),
                      const SizedBox(height: 10),
                      OutlinedButton.icon(
                        onPressed: () => context.push('/invitation'),
                        icon: const Icon(Icons.link),
                        label: const Text('Saisir un jeton d’invitation'),
                      ),
                    ],
                  ],
                );
              }

              return ListView(
                physics: const AlwaysScrollableScrollPhysics(),
                padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
                children: [
                  if (_horsLigne) ...[
                    const _BandeauHorsLigne(),
                    const SizedBox(height: 12),
                  ],
                  Text(
                    'Les groupes auxquels vous participez',
                    style: theme.textTheme.bodyMedium?.copyWith(
                      color: Colors.white60,
                    ),
                  ),
                  const SizedBox(height: 16),
                  for (final tontine in tontines) ...[
                    _CarteTontine(
                      tontine: tontine,
                      montant: _formaterMontant(tontine['montant_cotisation']),
                      onTap: () => context.push(
                        '/tontines/${tontine['id']}',
                        extra: tontine['nom']?.toString(),
                      ),
                    ),
                    const SizedBox(height: 12),
                  ],
                ],
              );
            },
          ),
        ),
      ),
    );
  }
}

class _BandeauHorsLigne extends StatelessWidget {
  const _BandeauHorsLigne();

  @override
  Widget build(BuildContext context) {
    return const Card(
      child: Padding(
        padding: EdgeInsets.all(12),
        child: Row(
          children: [
            Icon(Icons.cloud_off_outlined),
            SizedBox(width: 10),
            Expanded(
              child: Text(
                'Hors ligne : données enregistrées en lecture seule.',
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _CarteTontine extends StatelessWidget {
  const _CarteTontine({
    required this.tontine,
    required this.montant,
    required this.onTap,
  });

  final Map<String, dynamic> tontine;
  final String montant;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final estPro = tontine['offre'] == 'pro';

    return Card(
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(18),
        child: Padding(
          padding: const EdgeInsets.all(18),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      tontine['nom']?.toString() ?? 'Tontine',
                      style: theme.textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 5,
                    ),
                    decoration: BoxDecoration(
                      color: estPro
                          ? theme.colorScheme.primary.withValues(alpha: 0.1)
                          : couleurSurface,
                      borderRadius: BorderRadius.circular(20),
                      border: Border.all(
                        color: estPro
                            ? theme.colorScheme.primary.withValues(alpha: 0.45)
                            : couleurBordure,
                      ),
                    ),
                    child: Text(
                      estPro ? 'Pro' : 'Freemium',
                      style: theme.textTheme.labelSmall?.copyWith(
                        color: estPro
                            ? theme.colorScheme.primary
                            : Colors.white60,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              Text(
                '$montant · ${tontine['frequence'] ?? ''}',
                style: theme.textTheme.bodyMedium,
              ),
              const SizedBox(height: 6),
              Text(
                '${tontine['nombre_membres_actifs'] ?? '—'} membres actifs'
                ' · Rôle : ${tontine['role_utilisateur'] ?? 'membre'}',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: Colors.white60,
                ),
              ),
              const SizedBox(height: 14),
              Row(
                children: [
                  Text(
                    'Ouvrir le tableau de bord',
                    style: theme.textTheme.labelLarge?.copyWith(
                      color: theme.colorScheme.primary,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const Spacer(),
                  Icon(Icons.arrow_forward, color: theme.colorScheme.primary),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
