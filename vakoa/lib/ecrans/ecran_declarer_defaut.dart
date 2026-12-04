import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../api/client_api.dart';

class EcranDeclarerDefaut extends ConsumerStatefulWidget {
  const EcranDeclarerDefaut({required this.identifiantTontine, super.key});

  final int identifiantTontine;

  @override
  ConsumerState<EcranDeclarerDefaut> createState() =>
      _EcranDeclarerDefautState();
}

class _EcranDeclarerDefautState extends ConsumerState<EcranDeclarerDefaut> {
  late Future<Map<String, dynamic>> _detail;
  int? _adhesionSelectionnee;
  int? _cycleSelectionne;
  String _mode = 'egal';
  final _motif = TextEditingController();
  bool _chargement = false;
  Map<String, dynamic>? _simulation;

  @override
  void initState() {
    super.initState();
    _detail = _chargerDetail();
  }

  @override
  void dispose() {
    _motif.dispose();
    super.dispose();
  }

  Future<Map<String, dynamic>> _chargerDetail() async {
    final reponse = await ref
        .read(clientApiProvider)
        .dio
        .get<Map<String, dynamic>>('tontines/${widget.identifiantTontine}/');
    final detail = reponse.data ?? const {};
    final cycle = detail['cycle_actuel'];
    if (cycle is Map) {
      _cycleSelectionne = cycle['id'] is num
          ? (cycle['id'] as num).toInt()
          : null;
    }
    return detail;
  }

  Future<void> _traiter({required bool confirmer}) async {
    final cycle = _cycleSelectionne;
    final adhesion = _adhesionSelectionnee;
    if (cycle == null || adhesion == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Sélectionnez le cycle et le membre défaillant.'),
        ),
      );
      return;
    }
    if (confirmer && _motif.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Le motif est obligatoire.')),
      );
      return;
    }

    setState(() => _chargement = true);
    try {
      final dio = ref.read(clientApiProvider).dio;
      final data = <String, dynamic>{
        'cycle_id': cycle,
        'adhesion_id': adhesion,
        'mode_repartition': _mode,
      };
      if (confirmer) data['motif'] = _motif.text.trim();
      final reponse = confirmer
          ? await dio.post<Map<String, dynamic>>(
              'tontines/${widget.identifiantTontine}/defauts/',
              data: data,
            )
          : await dio.post<Map<String, dynamic>>(
              'tontines/${widget.identifiantTontine}/couverture/simuler/',
              data: data,
            );
      if (!mounted) return;
      setState(() => _simulation = reponse.data);
      if (confirmer) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Déclaration enregistrée.')),
        );
      }
    } on DioException catch (erreur) {
      final donnees = erreur.response?.data;
      final message = donnees is Map
          ? donnees['erreur']?.toString() ?? donnees['detail']?.toString()
          : null;
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(message ?? 'Impossible de traiter la couverture.'),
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
        title: const Text('Déclarer un défaut'),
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
                child: Text('Impossible de charger le cycle.'),
              );
            }
            final membres = (instantane.data?['membres'] as List? ?? const [])
                .whereType<Map>()
                .map((membre) => Map<String, dynamic>.from(membre))
                .toList(growable: false);
            return ListView(
              padding: const EdgeInsets.all(20),
              children: [
                DropdownButtonFormField<int>(
                  initialValue: _adhesionSelectionnee,
                  items: membres
                      .where((membre) => membre['adhesion_id'] is num)
                      .map(
                        (membre) => DropdownMenuItem<int>(
                          value: (membre['adhesion_id'] as num).toInt(),
                          child: Text(membre['nom']?.toString() ?? 'Membre'),
                        ),
                      )
                      .toList(),
                  onChanged: (valeur) =>
                      setState(() => _adhesionSelectionnee = valeur),
                  decoration: const InputDecoration(
                    labelText: 'Membre défaillant',
                  ),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: _mode,
                  items: const [
                    DropdownMenuItem(
                      value: 'egal',
                      child: Text('Répartition égale'),
                    ),
                    DropdownMenuItem(
                      value: 'selon_mains',
                      child: Text('Selon le nombre de mains'),
                    ),
                  ],
                  onChanged: (valeur) {
                    if (valeur != null) setState(() => _mode = valeur);
                  },
                  decoration: const InputDecoration(
                    labelText: 'Mode de répartition',
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _motif,
                  maxLines: 3,
                  decoration: const InputDecoration(
                    labelText: 'Motif',
                    hintText: 'Expliquez la situation constatée',
                  ),
                ),
                const SizedBox(height: 16),
                OutlinedButton(
                  onPressed: _chargement
                      ? null
                      : () => _traiter(confirmer: false),
                  child: const Text('Simuler la couverture'),
                ),
                const SizedBox(height: 10),
                FilledButton(
                  onPressed: _chargement
                      ? null
                      : () => _traiter(confirmer: true),
                  child: _chargement
                      ? const SizedBox(
                          width: 22,
                          height: 22,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Text('Déclarer le défaut'),
                ),
                if (_simulation != null) ...[
                  const SizedBox(height: 20),
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Résultat de couverture',
                            style: theme.textTheme.titleMedium,
                          ),
                          const SizedBox(height: 8),
                          Text(
                            'Montant manquant : ${_simulation!['montant_manquant']} FCFA',
                          ),
                          Text(
                            'Réserve utilisée : ${_simulation!['reserve_utilisee']} FCFA',
                          ),
                          Text(
                            'Reste à répartir : ${_simulation!['reste_a_repartir']} FCFA',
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
