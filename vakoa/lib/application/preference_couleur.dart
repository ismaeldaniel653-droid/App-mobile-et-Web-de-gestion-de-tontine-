import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'palette_vakoa.dart';

final preferencesProvider = Provider<SharedPreferences>((ref) {
  throw StateError('SharedPreferences doit être initialisé dans main().');
});

final couleurAccentProvider = NotifierProvider<CouleurAccentNotifier, Color>(
  CouleurAccentNotifier.new,
);

class CouleurAccentNotifier extends Notifier<Color> {
  static const _cleCouleurAccent = 'vakoa-accent';

  @override
  Color build() {
    final valeur = ref.watch(preferencesProvider).getInt(_cleCouleurAccent);
    if (valeur == null) return teintesAccent.first.couleur;

    final couleur = Color(valeur);
    final estDisponible = teintesAccent.any(
      (teinte) => teinte.couleur.toARGB32() == couleur.toARGB32(),
    );
    return estDisponible ? couleur : teintesAccent.first.couleur;
  }

  Future<void> choisir(Color couleur) async {
    final teinteValide = teintesAccent.any(
      (teinte) => teinte.couleur.toARGB32() == couleur.toARGB32(),
    );
    if (!teinteValide) {
      throw ArgumentError.value(couleur, 'couleur', 'Couleur non disponible.');
    }

    final ancienneCouleur = state;
    state = couleur;
    try {
      final enregistre = await ref
          .read(preferencesProvider)
          .setInt(_cleCouleurAccent, couleur.toARGB32());
      if (!enregistre) {
        throw StateError('La couleur choisie n’a pas pu être enregistrée.');
      }
    } catch (_) {
      state = ancienneCouleur;
      rethrow;
    }
  }

  Future<void> reinitialiser() {
    return choisir(teintesAccent.first.couleur);
  }
}
