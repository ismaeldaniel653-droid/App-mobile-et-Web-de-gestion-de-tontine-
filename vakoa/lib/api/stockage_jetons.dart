import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class StockageJetons {
  const StockageJetons({this.stockage = const FlutterSecureStorage()});

  static const _cleJetonAcces = 'vakoa_jeton_acces';
  static const _cleJetonRafraichissement = 'vakoa_jeton_rafraichissement';

  final FlutterSecureStorage stockage;

  Future<String?> lireJetonAcces() {
    return stockage.read(key: _cleJetonAcces);
  }

  Future<String?> lireJetonRafraichissement() {
    return stockage.read(key: _cleJetonRafraichissement);
  }

  Future<void> enregistrerJetons({
    required String acces,
    required String rafraichissement,
  }) async {
    await stockage.write(key: _cleJetonAcces, value: acces);
    await stockage.write(
      key: _cleJetonRafraichissement,
      value: rafraichissement,
    );
  }

  Future<void> effacerJetons() async {
    await stockage.delete(key: _cleJetonAcces);
    await stockage.delete(key: _cleJetonRafraichissement);
  }

  Future<String?> lireDonneePrivee(String cle) {
    return stockage.read(key: cle);
  }

  Future<void> enregistrerDonneePrivee(String cle, String valeur) {
    return stockage.write(key: cle, value: valeur);
  }

  Future<void> effacerDonneesPriveesAvecPrefixe(String prefixe) async {
    final donnees = await stockage.readAll();
    for (final cle in donnees.keys.where((cle) => cle.startsWith(prefixe))) {
      await stockage.delete(key: cle);
    }
  }
}

final stockageJetonsProvider = Provider<StockageJetons>((ref) {
  return const StockageJetons();
});
