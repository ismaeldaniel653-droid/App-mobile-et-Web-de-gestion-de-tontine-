import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'stockage_jetons.dart';

class CacheLectureSeule {
  const CacheLectureSeule({required this.stockage});

  final StockageJetons stockage;

  Future<String?> _cleUtilisateur() async {
    final jeton = await stockage.lireJetonAcces();
    if (jeton == null) return null;
    final parties = jeton.split('.');
    if (parties.length != 3) return null;

    final charge = jsonDecode(
      utf8.decode(base64Url.decode(base64Url.normalize(parties[1]))),
    );
    if (charge is! Map) return null;
    final identifiant = charge['user_id'] ?? charge['sub'];
    if (identifiant == null) return null;
    final valeur = identifiant.toString().replaceAll(
      RegExp(r'[^A-Za-z0-9_-]'),
      '',
    );
    return valeur.isEmpty ? null : 'vakoa_cache_${valeur}_';
  }

  Future<void> enregistrerListeTontines(
    List<Map<String, dynamic>> tontines,
  ) async {
    final cle = await _cleUtilisateur();
    if (cle == null) return;
    await stockage.enregistrerDonneePrivee('${cle}liste', jsonEncode(tontines));
  }

  Future<List<Map<String, dynamic>>?> lireListeTontines() async {
    final cle = await _cleUtilisateur();
    if (cle == null) return null;
    final contenu = await stockage.lireDonneePrivee('${cle}liste');
    if (contenu == null) return null;
    final donnees = jsonDecode(contenu);
    if (donnees is! List) {
      throw const FormatException(
        'Le cache de la liste des tontines est invalide.',
      );
    }
    return donnees
        .map((element) {
          if (element is! Map) {
            throw const FormatException('Une tontine du cache est invalide.');
          }
          return Map<String, dynamic>.from(element);
        })
        .toList(growable: false);
  }

  Future<void> enregistrerDetailTontine(
    int identifiant,
    Map<String, dynamic> detail,
  ) async {
    final cle = await _cleUtilisateur();
    if (cle == null) return;
    await stockage.enregistrerDonneePrivee(
      '${cle}detail_$identifiant',
      jsonEncode(detail),
    );
  }

  Future<Map<String, dynamic>?> lireDetailTontine(int identifiant) async {
    final cle = await _cleUtilisateur();
    if (cle == null) return null;
    final contenu = await stockage.lireDonneePrivee(
      '${cle}detail_$identifiant',
    );
    if (contenu == null) return null;
    final donnees = jsonDecode(contenu);
    if (donnees is! Map) {
      throw const FormatException(
        'Le détail de tontine en cache est invalide.',
      );
    }
    return Map<String, dynamic>.from(donnees);
  }

  Future<void> effacerDonneesUtilisateur() async {
    final cle = await _cleUtilisateur();
    if (cle == null) return;
    await stockage.effacerDonneesPriveesAvecPrefixe(cle);
  }
}

final cacheLectureSeuleProvider = Provider<CacheLectureSeule>((ref) {
  return CacheLectureSeule(stockage: ref.watch(stockageJetonsProvider));
});
