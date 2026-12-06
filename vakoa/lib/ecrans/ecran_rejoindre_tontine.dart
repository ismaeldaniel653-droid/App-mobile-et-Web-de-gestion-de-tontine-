import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../api/client_api.dart';
import '../api/stockage_jetons.dart';

class EcranRejoindreTontine extends ConsumerStatefulWidget {
  const EcranRejoindreTontine({required this.jeton, super.key});

  final String jeton;

  @override
  ConsumerState<EcranRejoindreTontine> createState() =>
      _EcranRejoindreTontineState();
}

class _EcranRejoindreTontineState extends ConsumerState<EcranRejoindreTontine> {
  late Future<Map<String, dynamic>> _apercu;
  bool _chargement = false;
  String? _erreur;

  @override
  void initState() {
    super.initState();
    _apercu = _chargerApercu();
  }

  Future<Map<String, dynamic>> _chargerApercu() async {
    final reponse = await ref
        .read(clientApiProvider)
        .dio
        .get<Map<String, dynamic>>('tontines/invitations/${widget.jeton}/');
    if (reponse.data == null) {
      throw const FormatException(
        'Les détails de cette invitation sont invalides.',
      );
    }
    return reponse.data!;
  }

  Future<void> _rejoindre() async {
    setState(() {
      _chargement = true;
      _erreur = null;
    });
    try {
      final stockage = ref.read(stockageJetonsProvider);
      final jetonAcces = await stockage.lireJetonAcces();
      if (jetonAcces == null || jetonAcces.isEmpty) {
        if (mounted) {
          context.go(
            '/connexion?invitation=${Uri.encodeQueryComponent(widget.jeton)}',
          );
        }
        return;
      }

      final reponse = await ref
          .read(clientApiProvider)
          .dio
          .post<Map<String, dynamic>>(
            'tontines/rejoindre/',
            data: {'jeton': widget.jeton},
          );
      final identifiant = reponse.data?['tontine'];
      if (identifiant is! num || identifiant.toInt() <= 0) {
        throw const FormatException(
          'La réponse ne contient pas la tontine rejointe.',
        );
      }
      if (mounted) context.go('/tontines/${identifiant.toInt()}');
    } on DioException catch (erreur) {
      if (mounted) setState(() => _erreur = _messageErreur(erreur));
    } on FormatException catch (erreur) {
      if (mounted) setState(() => _erreur = erreur.message);
    } finally {
      if (mounted) setState(() => _chargement = false);
    }
  }

  String _messageErreur(DioException erreur) {
    final donnees = erreur.response?.data;
    if (donnees is Map) {
      final message = donnees['erreur'] ?? donnees['detail'];
      if (message is String && message.isNotEmpty) return message;
    }
    return erreur.response == null
        ? 'Connexion au serveur impossible.'
        : 'Cette invitation est invalide, expirée ou déjà utilisée.';
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          onPressed: () => context.go('/'),
          icon: const Icon(Icons.arrow_back),
        ),
        title: const Text('Invitation à une tontine'),
      ),
      body: SafeArea(
        child: FutureBuilder<Map<String, dynamic>>(
          future: _apercu,
          builder: (context, instantane) {
            if (instantane.connectionState == ConnectionState.waiting) {
              return const Center(child: CircularProgressIndicator());
            }
            if (instantane.hasError) {
              return Center(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Text(
                    'Invitation introuvable ou expirée. '
                    'Demandez un nouveau lien au président.',
                    textAlign: TextAlign.center,
                    style: theme.textTheme.titleMedium,
                  ),
                ),
              );
            }
            final donnees = instantane.data!;
            return ListView(
              padding: const EdgeInsets.all(24),
              children: [
                const Icon(Icons.groups_2_outlined, size: 56),
                const SizedBox(height: 18),
                Text(
                  donnees['nom_tontine']?.toString() ?? 'Tontine',
                  textAlign: TextAlign.center,
                  style: theme.textTheme.headlineSmall?.copyWith(
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 12),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(18),
                    child: Column(
                      children: [
                        Text(
                          '${donnees['montant_cotisation']} FCFA',
                          style: theme.textTheme.titleLarge?.copyWith(
                            color: theme.colorScheme.primary,
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          '${donnees['frequence']} · Offre ${donnees['offre']}',
                        ),
                      ],
                    ),
                  ),
                ),
                if (_erreur != null) ...[
                  const SizedBox(height: 12),
                  Text(
                    _erreur!,
                    style: TextStyle(color: theme.colorScheme.error),
                    textAlign: TextAlign.center,
                  ),
                ],
                const SizedBox(height: 20),
                FilledButton(
                  onPressed: _chargement ? null : _rejoindre,
                  child: _chargement
                      ? const SizedBox(
                          width: 22,
                          height: 22,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Text('Rejoindre cette tontine'),
                ),
              ],
            );
          },
        ),
      ),
    );
  }
}
