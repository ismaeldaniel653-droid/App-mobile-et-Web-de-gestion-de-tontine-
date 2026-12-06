import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:share_plus/share_plus.dart';

import '../api/client_api.dart';

class EcranGestionMembres extends ConsumerStatefulWidget {
  const EcranGestionMembres({required this.identifiantTontine, super.key});

  final int identifiantTontine;

  @override
  ConsumerState<EcranGestionMembres> createState() =>
      _EcranGestionMembresState();
}

class _EcranGestionMembresState extends ConsumerState<EcranGestionMembres> {
  late Future<Map<String, dynamic>> _detail;
  bool _chargementInvitation = false;
  final Map<int, bool> _rolesEnCours = {};

  @override
  void initState() {
    super.initState();
    _detail = _chargerDetail();
  }

  Future<Map<String, dynamic>> _chargerDetail() async {
    final reponse = await ref
        .read(clientApiProvider)
        .dio
        .get<Map<String, dynamic>>('tontines/${widget.identifiantTontine}/');
    if (reponse.data == null) {
      throw const FormatException('Le détail de la tontine est invalide.');
    }
    return reponse.data!;
  }

  Future<void> _recharger() async {
    setState(() => _detail = _chargerDetail());
    await _detail;
  }

  Future<void> _creerInvitation(String role) async {
    setState(() => _chargementInvitation = true);
    try {
      final reponse = await ref
          .read(clientApiProvider)
          .dio
          .post<Map<String, dynamic>>(
            'tontines/${widget.identifiantTontine}/inviter/',
            data: {'role_propose': role},
          );
      final jeton = reponse.data?['jeton'];
      if (jeton is! String || jeton.isEmpty) {
        throw const FormatException('Le serveur n’a pas renvoyé le lien.');
      }
      final lienWeb = Uri.tryParse(lienWebInvitation);
      final message = lienWeb != null && lienWeb.hasAuthority
          ? 'Rejoins ma tontine sur Vakoa : '
                '${lienWeb.replace(path: '/rejoindre/$jeton')}'
          : 'Invitation Vakoa — jeton : $jeton\n'
                'Ouvre l’application Vakoa et saisis ce jeton.';
      await Share.share(message);
    } on DioException catch (erreur) {
      if (mounted) _afficherErreur(_messageErreur(erreur));
    } on FormatException catch (erreur) {
      if (mounted) _afficherErreur(erreur.message);
    } finally {
      if (mounted) setState(() => _chargementInvitation = false);
    }
  }

  Future<void> _changerRole(int utilisateurId, String role) async {
    setState(() => _rolesEnCours[utilisateurId] = true);
    try {
      await ref
          .read(clientApiProvider)
          .dio
          .patch<Map<String, dynamic>>(
            'tontines/${widget.identifiantTontine}/membres/'
            '$utilisateurId/role/',
            data: {'role': role},
          );
      await _recharger();
    } on DioException catch (erreur) {
      if (mounted) _afficherErreur(_messageErreur(erreur));
    } finally {
      if (mounted) {
        setState(() => _rolesEnCours.remove(utilisateurId));
      }
    }
  }

  String _messageErreur(DioException erreur) {
    final donnees = erreur.response?.data;
    if (donnees is Map) {
      final message = donnees['erreur'] ?? donnees['detail'];
      if (message is String && message.isNotEmpty) return message;
    }
    if (erreur.response?.statusCode == 403) {
      return 'Cette action est réservée au président de la tontine.';
    }
    return erreur.response == null
        ? 'Connexion au serveur impossible.'
        : 'La demande n’a pas pu aboutir.';
  }

  void _afficherErreur(String message) {
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          onPressed: () => context.pop(),
          icon: const Icon(Icons.arrow_back),
        ),
        title: const Text('Membres et invitations'),
      ),
      body: SafeArea(
        child: FutureBuilder<Map<String, dynamic>>(
          future: _detail,
          builder: (context, instantane) {
            if (instantane.connectionState == ConnectionState.waiting) {
              return const Center(child: CircularProgressIndicator());
            }
            if (instantane.hasError) {
              return Center(
                child: FilledButton(
                  onPressed: () => setState(() => _detail = _chargerDetail()),
                  child: const Text('Réessayer'),
                ),
              );
            }
            final detail = instantane.data!;
            final membres = (detail['membres'] as List? ?? const [])
                .whereType<Map>()
                .map((membre) => Map<String, dynamic>.from(membre))
                .toList(growable: false);
            final estPresident = detail['role_utilisateur'] == 'president';
            return RefreshIndicator(
              onRefresh: _recharger,
              child: ListView(
                physics: const AlwaysScrollableScrollPhysics(),
                padding: const EdgeInsets.all(20),
                children: [
                  if (estPresident) ...[
                    Text(
                      'Inviter un membre',
                      style: theme.textTheme.titleMedium,
                    ),
                    const SizedBox(height: 8),
                    if (_chargementInvitation)
                      const Center(child: CircularProgressIndicator())
                    else
                      Wrap(
                        spacing: 10,
                        runSpacing: 8,
                        children: [
                          OutlinedButton.icon(
                            onPressed: () => _creerInvitation('membre'),
                            icon: const Icon(Icons.person_add_alt_1),
                            label: const Text('Inviter un membre'),
                          ),
                          OutlinedButton.icon(
                            onPressed: () => _creerInvitation('tresorier'),
                            icon: const Icon(
                              Icons.account_balance_wallet_outlined,
                            ),
                            label: const Text('Inviter un trésorier'),
                          ),
                        ],
                      ),
                    const SizedBox(height: 20),
                  ],
                  Text(
                    'Membres actifs (${membres.length})',
                    style: theme.textTheme.titleMedium,
                  ),
                  const SizedBox(height: 10),
                  for (final membre in membres) ...[
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 14,
                          vertical: 8,
                        ),
                        child: Row(
                          children: [
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(membre['nom']?.toString() ?? 'Membre'),
                                  const SizedBox(height: 4),
                                  Text(
                                    '${membre['mains'] ?? 1} main(s)',
                                    style: theme.textTheme.bodySmall?.copyWith(
                                      color: Colors.white60,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                            if (estPresident &&
                                membre['id'] is num &&
                                membre['role'] != 'president')
                              DropdownButton<String>(
                                value: membre['role']?.toString() ?? 'membre',
                                items: const [
                                  DropdownMenuItem(
                                    value: 'membre',
                                    child: Text('Membre'),
                                  ),
                                  DropdownMenuItem(
                                    value: 'tresorier',
                                    child: Text('Trésorier'),
                                  ),
                                ],
                                onChanged:
                                    _rolesEnCours[(membre['id'] as num)
                                            .toInt()] ==
                                        true
                                    ? null
                                    : (role) {
                                        if (role != null) {
                                          _changerRole(
                                            (membre['id'] as num).toInt(),
                                            role,
                                          );
                                        }
                                      },
                              )
                            else
                              Text(
                                membre['role']?.toString() ?? 'membre',
                                style: theme.textTheme.labelMedium,
                              ),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(height: 8),
                  ],
                ],
              ),
            );
          },
        ),
      ),
    );
  }
}

const lienWebInvitation = String.fromEnvironment(
  'VAKOA_LIEN_WEB',
  defaultValue: '',
);
