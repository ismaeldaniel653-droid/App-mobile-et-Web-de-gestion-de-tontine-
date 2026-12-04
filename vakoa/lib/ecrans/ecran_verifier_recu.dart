import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../api/client_api.dart';

class EcranVerifierRecu extends ConsumerStatefulWidget {
  const EcranVerifierRecu({required this.identifiantTontine, super.key});

  final int identifiantTontine;

  @override
  ConsumerState<EcranVerifierRecu> createState() => _EcranVerifierRecuState();
}

class _EcranVerifierRecuState extends ConsumerState<EcranVerifierRecu> {
  final _code = TextEditingController();
  bool _chargement = false;
  Map<String, dynamic>? _recu;
  bool _cherche = false;

  @override
  void dispose() {
    _code.dispose();
    super.dispose();
  }

  Future<void> _verifier() async {
    final code = _code.text.trim().toUpperCase();
    if (!RegExp(r'^[A-F0-9]{6}$').hasMatch(code)) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Saisissez un code de 6 caractères hexadécimaux.'),
        ),
      );
      return;
    }
    setState(() {
      _chargement = true;
      _cherche = true;
      _recu = null;
    });
    try {
      final reponse = await ref
          .read(clientApiProvider)
          .dio
          .get<Map<String, dynamic>>(
            'tontines/${widget.identifiantTontine}/recu/verifier/',
            queryParameters: {'code': code},
          );
      if (!mounted) return;
      setState(() {
        final valide = reponse.data?['valide'] == true;
        _recu = valide && reponse.data?['recu'] is Map
            ? Map<String, dynamic>.from(reponse.data!['recu'] as Map)
            : null;
      });
    } on DioException catch (_) {
      if (mounted) setState(() => _recu = null);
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
        title: const Text('Vérifier un reçu'),
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            TextField(
              controller: _code,
              maxLength: 6,
              textCapitalization: TextCapitalization.characters,
              decoration: const InputDecoration(
                labelText: 'Code de vérification',
                hintText: 'A1B2C3',
                counterText: '',
              ),
            ),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: _chargement ? null : _verifier,
              child: _chargement
                  ? const SizedBox(
                      width: 22,
                      height: 22,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Text('Contrôler l’authenticité'),
            ),
            if (_cherche && !_chargement) ...[
              const SizedBox(height: 20),
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: _recu == null
                      ? Row(
                          children: [
                            const Icon(
                              Icons.cancel_outlined,
                              color: Colors.redAccent,
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Text(
                                'Code invalide ou reçu falsifié.',
                                style: theme.textTheme.titleSmall,
                              ),
                            ),
                          ],
                        )
                      : Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                const Icon(
                                  Icons.verified,
                                  color: Colors.greenAccent,
                                ),
                                const SizedBox(width: 10),
                                Text(
                                  'Reçu authentique',
                                  style: theme.textTheme.titleMedium,
                                ),
                              ],
                            ),
                            const SizedBox(height: 12),
                            Text('Membre : ${_recu!['nom_membre']}'),
                            Text('Montant : ${_recu!['montant']} FCFA'),
                            Text('Tontine : ${_recu!['nom_tontine']}'),
                            Text('Cycle : ${_recu!['numero_cycle']}'),
                            Text('Date : ${_recu!['date']}'),
                          ],
                        ),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
