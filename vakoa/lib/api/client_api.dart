import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'stockage_jetons.dart';

const urlApiMobile = String.fromEnvironment(
  'VAKOA_API_BASE_URL',
  defaultValue: 'https://app-mobile-et-web-de-gestion-de-tontine.onrender.com/api/',
);

class ClientApi {
  ClientApi({required String urlApi, required this.stockage})
    : _dio = Dio(
        BaseOptions(
          baseUrl: _normaliserUrl(urlApi),
          connectTimeout: const Duration(seconds: 15),
          receiveTimeout: const Duration(seconds: 15),
          sendTimeout: const Duration(seconds: 15),
          headers: const {Headers.acceptHeader: 'application/json'},
        ),
      ) {
    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          try {
            final acces = await stockage.lireJetonAcces();
            if (acces != null && acces.isNotEmpty) {
              options.headers['Authorization'] = 'Bearer $acces';
            }
            handler.next(options);
          } catch (erreur) {
            handler.reject(
              DioException(
                requestOptions: options,
                error: erreur,
                message: 'Impossible de lire le jeton d’accès sécurisé.',
              ),
            );
          }
        },
        onError: (erreur, handler) async {
          final requete = erreur.requestOptions;
          final url = requete.uri.path;
          final estRouteAuth =
              url.endsWith('/auth/demander-code/') ||
              url.endsWith('/auth/verifier-code/') ||
              url.endsWith('/auth/rafraichir/');
          if (erreur.response?.statusCode != 401 ||
              requete.extra['vakoa_rejouee'] == true ||
              estRouteAuth) {
            handler.next(erreur);
            return;
          }

          requete.extra['vakoa_rejouee'] = true;
          try {
            final acces = await (_rafraichissementEnCours ??= _rafraichir());
            _rafraichissementEnCours = null;
            if (acces == null) {
              await stockage.effacerJetons();
              handler.next(erreur);
              return;
            }
            requete.headers['Authorization'] = 'Bearer $acces';
            handler.resolve(await _dio.fetch<dynamic>(requete));
          } catch (_) {
            _rafraichissementEnCours = null;
            await stockage.effacerJetons();
            handler.next(erreur);
          }
        },
      ),
    );
  }

  final StockageJetons stockage;
  final Dio _dio;
  Future<String?>? _rafraichissementEnCours;

  Dio get dio => _dio;

  Future<String?> _rafraichir() async {
    final rafraichissement = await stockage.lireJetonRafraichissement();
    if (rafraichissement == null || rafraichissement.isEmpty) return null;

    final clientRafraichissement = Dio(
      BaseOptions(
        baseUrl: _dio.options.baseUrl,
        connectTimeout: _dio.options.connectTimeout,
        receiveTimeout: _dio.options.receiveTimeout,
        headers: const {Headers.acceptHeader: 'application/json'},
      ),
    );
    final reponse = await clientRafraichissement.post<Map<String, dynamic>>(
      'auth/rafraichir/',
      data: {'refresh': rafraichissement},
    );
    final acces = reponse.data?['acces'] ?? reponse.data?['access'];
    if (acces is! String || acces.isEmpty) {
      throw const FormatException(
        'Le serveur n’a pas renvoyé de jeton d’accès.',
      );
    }

    final nouveauRafraichissement =
        reponse.data?['rafraichissement'] ?? reponse.data?['refresh'];
    await stockage.enregistrerJetons(
      acces: acces,
      rafraichissement: nouveauRafraichissement is String
          ? nouveauRafraichissement
          : rafraichissement,
    );
    return acces;
  }

  void fermer() {
    _dio.close(force: true);
  }

  static String _normaliserUrl(String urlApi) {
    final url = urlApi.trim();
    final uri = Uri.tryParse(url);
    final protocoleSecurise = uri?.scheme == 'https';
    final httpAutoriseEnDebug = kDebugMode && uri?.scheme == 'http';

    if (uri == null ||
        !uri.hasAuthority ||
        (!protocoleSecurise && !httpAutoriseEnDebug)) {
      throw ArgumentError.value(
        urlApi,
        'urlApi',
        'L’API doit utiliser HTTPS hors mode debug.',
      );
    }

    return url.endsWith('/') ? url : '$url/';
  }
}

final clientApiProvider = Provider<ClientApi>((ref) {
  final client = ClientApi(
    urlApi: urlApiMobile,
    stockage: ref.watch(stockageJetonsProvider),
  );
  ref.onDispose(client.fermer);
  return client;
});
