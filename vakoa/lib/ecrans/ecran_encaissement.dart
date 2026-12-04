import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:share_plus/share_plus.dart';

import '../api/client_api.dart';

class EcranEncaissement extends ConsumerStatefulWidget {
  const EcranEncaissement({required this.identifiantTontine, super.key});

  final int identifiantTontine;

  @override
  ConsumerState<EcranEncaissement> createState() => _EcranEncaissementState();
}

class _EcranEncaissementState extends ConsumerState<EcranEncaissement> {
  late Future<Map<String, dynamic>> _detail;
  int? _adhesionSelectionnee;
  int? _cotisationSelectionnee;
  final _montant = TextEditingController();
  String _mode = 'especes';
  bool _chargement = false;
  Map<String, dynamic>? _recu;

  @override
  void initState() {
    super.initState();
    _detail = _chargerDetail();
  }

  @override
  void dispose() {
    _montant.dispose();
    super.dispose();
  }

  Future<Map<String, dynamic>> _chargerDetail() async {
    final reponse = await ref
        .read(clientApiProvider)
        .dio
        .get<Map<String, dynamic>>('tontines/${widget.identifiantTontine}/');
    return reponse.data ?? const {};
  }

  Future<void> _selectionnerMembre(Map<String, dynamic> membre) async {
    final cotisation = membre['cotisation_id'];
    final reste =
        (membre['montant_du'] is num ? membre['montant_du'] as num : 0)
            .toInt() -
        (membre['montant_paye'] is num ? membre['montant_paye'] as num : 0)
            .toInt();
    setState(() {
      _adhesionSelectionnee = membre['adhesion_id'] is num
          ? (membre['adhesion_id'] as num).toInt()
          : null;
      _cotisationSelectionnee = cotisation is num ? cotisation.toInt() : null;
      _montant.text = reste > 0 ? '$reste' : '';
      _recu = null;
    });
  }

  Future<void> _enregistrer() async {
    final cotisation = _cotisationSelectionnee;
    final montant = int.tryParse(_montant.text.trim());
    if (cotisation == null) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Sélectionnez un membre.')));
      return;
    }
    if (montant == null || montant <= 0) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Saisissez un montant valide.')),
      );
      return;
    }

    setState(() => _chargement = true);
    try {
      final reponse = await ref
          .read(clientApiProvider)
          .dio
          .post<Map<String, dynamic>>(
            'tontines/${widget.identifiantTontine}/cotisations/$cotisation/paiements/',
            data: {'montant': montant, 'mode': _mode},
          );
      if (!mounted) return;
      setState(() => _recu = reponse.data);
      setState(() => _detail = _chargerDetail());
    } on DioException catch (erreur) {
      final donnees = erreur.response?.data;
      final message = donnees is Map
          ? donnees['erreur']?.toString() ?? donnees['detail']?.toString()
          : null;
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(message ?? 'Impossible d’enregistrer le paiement.'),
          ),
        );
      }
    } finally {
      if (mounted) setState(() => _chargement = false);
    }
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
        title: const Text('Encaisser un paiement'),
      ),
      body: SafeArea(
        child: FutureBuilder<Map<String, dynamic>>(
          future: _detail,
          builder: (context, instantane) {
            if (instantane.connectionState == ConnectionState.waiting) {
              return const Center(child: CircularProgressIndicator());
            }
            if (instantane.hasError) {
              return const Center(
                child: Text('Impossible de charger les membres.'),
              );
            }
            final membres = (instantane.data?['membres'] as List? ?? const [])
                .whereType<Map>()
                .map((membre) => Map<String, dynamic>.from(membre))
                .toList(growable: false);
            return ListView(
              padding: const EdgeInsets.all(20),
              children: [
                Text('Membre', style: theme.textTheme.titleSmall),
                const SizedBox(height: 8),
                for (final membre in membres) ...[
                  Card(
                    child: InkWell(
                      onTap: () => _selectionnerMembre(membre),
                      child: Padding(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 16,
                          vertical: 12,
                        ),
                        child: Row(
                          children: [
                            Icon(
                              _adhesionSelectionnee ==
                                      (membre['adhesion_id'] is num
                                          ? (membre['adhesion_id'] as num)
                                                .toInt()
                                          : null)
                                  ? Icons.radio_button_checked
                                  : Icons.radio_button_unchecked,
                              color: Theme.of(context).colorScheme.primary,
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(membre['nom']?.toString() ?? 'Membre'),
                                  const SizedBox(height: 4),
                                  Text(
                                    'Reste : ${((membre['montant_du'] is num ? (membre['montant_du'] as num).toInt() : 0) - (membre['montant_paye'] is num ? (membre['montant_paye'] as num).toInt() : 0))} FCFA',
                                    style: theme.textTheme.bodySmall,
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(height: 8),
                ],
                const SizedBox(height: 12),
                TextField(
                  controller: _montant,
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(
                    labelText: 'Montant encaissé',
                    suffixText: 'FCFA',
                  ),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: _mode,
                  items: const [
                    DropdownMenuItem(value: 'especes', child: Text('Espèces')),
                    DropdownMenuItem(
                      value: 'mobile_money',
                      child: Text('Mobile Money'),
                    ),
                    DropdownMenuItem(
                      value: 'virement',
                      child: Text('Virement'),
                    ),
                  ],
                  onChanged: (valeur) {
                    if (valeur != null) setState(() => _mode = valeur);
                  },
                  decoration: const InputDecoration(
                    labelText: 'Mode de paiement',
                  ),
                ),
                const SizedBox(height: 18),
                FilledButton(
                  onPressed: _chargement ? null : _enregistrer,
                  child: _chargement
                      ? const SizedBox(
                          width: 22,
                          height: 22,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Text('Enregistrer'),
                ),
                if (_recu != null) ...[
                  const SizedBox(height: 20),
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Reçu vérifiable',
                            style: theme.textTheme.titleMedium,
                          ),
                          const SizedBox(height: 8),
                          Text('Code : ${_recu!['code_verification']}'),
                          Text('Montant : ${_recu!['montant']} FCFA'),
                          Text('Membre : ${_recu!['nom_membre']}'),
                          const SizedBox(height: 12),
                          FilledButton.icon(
                            onPressed: () {
                              Share.share(
                                'Reçu Vakoa\nCode : ${_recu!['code_verification']}\n'
                                'Montant : ${_recu!['montant']} FCFA\n'
                                'Membre : ${_recu!['nom_membre']}',
                              );
                            },
                            icon: const Icon(Icons.share),
                            label: const Text('Partager sur WhatsApp'),
                          ),
                        ],
                      ),
                    ),
                  ),
                ],
              ],
            );
          },
        ),
      ),
    );
  }
}
