import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../api/client_api.dart';

class EcranCreationTontine extends ConsumerStatefulWidget {
  const EcranCreationTontine({super.key});

  @override
  ConsumerState<EcranCreationTontine> createState() =>
      _EcranCreationTontineState();
}

class _EcranCreationTontineState extends ConsumerState<EcranCreationTontine> {
  final _formulaire = GlobalKey<FormState>();
  final _nom = TextEditingController();
  final _montant = TextEditingController();
  final _mains = TextEditingController(text: '10');
  final _reserve = TextEditingController(text: '0');
  DateTime _dateDebut = DateTime.now();
  String _frequence = 'hebdomadaire';
  String _modePassage = 'ordre_fixe';
  bool _chargement = false;

  @override
  void dispose() {
    _nom.dispose();
    _montant.dispose();
    _mains.dispose();
    _reserve.dispose();
    super.dispose();
  }

  String _dateFormatee(DateTime date) =>
      '${date.year.toString().padLeft(4, '0')}-'
      '${date.month.toString().padLeft(2, '0')}-'
      '${date.day.toString().padLeft(2, '0')}';

  Future<void> _choisirDate() async {
    final date = await showDatePicker(
      context: context,
      initialDate: _dateDebut.isBefore(DateTime.now())
          ? DateTime.now()
          : _dateDebut,
      firstDate: DateTime.now(),
      lastDate: DateTime.now().add(const Duration(days: 3650)),
    );
    if (date != null && mounted) setState(() => _dateDebut = date);
  }

  Future<void> _creer() async {
    if (!_formulaire.currentState!.validate()) return;
    setState(() => _chargement = true);
    try {
      final reponse = await ref
          .read(clientApiProvider)
          .dio
          .post<Map<String, dynamic>>(
            'tontines/',
            data: {
              'nom': _nom.text.trim(),
              'montant_cotisation': int.parse(_montant.text),
              'frequence': _frequence,
              'nombre_mains_total': int.parse(_mains.text),
              'mode_passage': _modePassage,
              'pourcentage_reserve': int.parse(_reserve.text),
              'date_debut': _dateFormatee(_dateDebut),
            },
          );
      final identifiant = reponse.data?['id'];
      if (identifiant is! num || identifiant.toInt() <= 0) {
        throw const FormatException(
          'La réponse ne contient pas l’identifiant de la tontine créée.',
        );
      }
      if (mounted) context.go('/tontines/${identifiant.toInt()}');
    } on DioException catch (erreur) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(_messageErreur(erreur))));
      }
    } on FormatException catch (erreur) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(erreur.message)));
      }
    } finally {
      if (mounted) setState(() => _chargement = false);
    }
  }

  String _messageErreur(DioException erreur) {
    final donnees = erreur.response?.data;
    if (donnees is Map) {
      final detail = donnees['erreur'] ?? donnees['detail'];
      if (detail is String && detail.isNotEmpty) return detail;
      for (final valeur in donnees.values) {
        if (valeur is List && valeur.isNotEmpty) return valeur.first.toString();
      }
    }
    return erreur.response == null
        ? 'Serveur inaccessible. Vérifiez la connexion.'
        : 'La tontine n’a pas pu être créée. Vérifiez les champs.';
  }

  String? _validerEntier(String? valeur, {required int minimum, int? maximum}) {
    final nombre = int.tryParse((valeur ?? '').trim());
    if (nombre == null ||
        nombre < minimum ||
        (maximum != null && nombre > maximum)) {
      return maximum == null
          ? 'Saisissez un nombre supérieur ou égal à $minimum.'
          : 'Saisissez un nombre entre $minimum et $maximum.';
    }
    return null;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          onPressed: () => context.pop(),
          icon: const Icon(Icons.arrow_back),
        ),
        title: const Text('Créer une tontine'),
      ),
      body: SafeArea(
        child: Form(
          key: _formulaire,
          child: ListView(
            padding: const EdgeInsets.all(20),
            children: [
              TextFormField(
                controller: _nom,
                maxLength: 150,
                decoration: const InputDecoration(labelText: 'Nom du groupe'),
                validator: (valeur) => (valeur ?? '').trim().isEmpty
                    ? 'Saisissez le nom de la tontine.'
                    : null,
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _montant,
                keyboardType: TextInputType.number,
                decoration: const InputDecoration(
                  labelText: 'Cotisation par main',
                  suffixText: 'FCFA',
                ),
                validator: (valeur) => _validerEntier(valeur, minimum: 1),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                initialValue: _frequence,
                decoration: const InputDecoration(labelText: 'Fréquence'),
                items: const [
                  DropdownMenuItem(
                    value: 'hebdomadaire',
                    child: Text('Hebdomadaire'),
                  ),
                  DropdownMenuItem(
                    value: 'mensuelle',
                    child: Text('Mensuelle'),
                  ),
                ],
                onChanged: (valeur) {
                  if (valeur != null) setState(() => _frequence = valeur);
                },
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _mains,
                keyboardType: TextInputType.number,
                decoration: const InputDecoration(
                  labelText: 'Nombre total de mains / cycles',
                ),
                validator: (valeur) => _validerEntier(valeur, minimum: 1),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                initialValue: _modePassage,
                decoration: const InputDecoration(labelText: 'Mode de passage'),
                items: const [
                  DropdownMenuItem(
                    value: 'ordre_fixe',
                    child: Text('Ordre fixe'),
                  ),
                  DropdownMenuItem(value: 'encheres', child: Text('Enchères')),
                ],
                onChanged: (valeur) {
                  if (valeur != null) setState(() => _modePassage = valeur);
                },
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _reserve,
                keyboardType: TextInputType.number,
                decoration: const InputDecoration(
                  labelText: 'Pourcentage de réserve',
                  suffixText: '%',
                ),
                validator: (valeur) =>
                    _validerEntier(valeur, minimum: 0, maximum: 100),
              ),
              const SizedBox(height: 12),
              OutlinedButton.icon(
                onPressed: _choisirDate,
                icon: const Icon(Icons.calendar_today_outlined),
                label: Text('Début : ${_dateFormatee(_dateDebut)}'),
              ),
              const SizedBox(height: 20),
              FilledButton(
                onPressed: _chargement ? null : _creer,
                child: _chargement
                    ? const SizedBox(
                        width: 22,
                        height: 22,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Text('Créer le groupe'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
