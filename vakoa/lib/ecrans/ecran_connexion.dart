import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../api/client_api.dart';
import '../api/stockage_jetons.dart';

class EcranConnexion extends ConsumerStatefulWidget {
  const EcranConnexion({this.jetonInvitation, super.key});

  final String? jetonInvitation;

  @override
  ConsumerState<EcranConnexion> createState() => _EcranConnexionState();
}

class _EcranConnexionState extends ConsumerState<EcranConnexion> {
  final _telephone = TextEditingController(text: '+237');
  final _code = TextEditingController();
  bool _codeEnvoye = false;
  bool _consentementAccepte = false;
  bool _chargement = false;
  String? _erreur;
  String? _confirmation;

  @override
  void dispose() {
    _telephone.dispose();
    _code.dispose();
    super.dispose();
  }

  Future<void> _soumettre() async {
    FocusScope.of(context).unfocus();
    setState(() {
      _chargement = true;
      _erreur = null;
      _confirmation = null;
    });

    try {
      final api = ref.read(clientApiProvider).dio;
      if (!_codeEnvoye) {
        final reponse = await api.post<Map<String, dynamic>>(
          'auth/demander-code/',
          data: {'telephone': _telephone.text.trim()},
        );
        if (!mounted) return;
        setState(() {
          _codeEnvoye = true;
          final codeTest = reponse.data?['code_test'];
          if (codeTest is String) _code.text = codeTest;
          _confirmation = codeTest is String
              ? 'Mode test local : aucun SMS ni WhatsApp envoyé. Le code est prérempli.'
              : 'Un code de vérification a été demandé. Vérifiez vos messages.';
        });
        return;
      }

      if (!_consentementAccepte) {
        setState(
          () => _erreur = 'Veuillez accepter les conditions pour continuer.',
        );
        return;
      }

      final reponse = await api.post<Map<String, dynamic>>(
        'auth/verifier-code/',
        data: {
          'telephone': _telephone.text.trim(),
          'code': _code.text.trim(),
          'version_consentement': 'v1',
          'type_consentement': 'conditions_utilisation',
        },
      );
      final donnees = reponse.data;
      final acces = donnees?['acces'];
      final rafraichissement = donnees?['rafraichissement'];
      if (acces is! String ||
          acces.isEmpty ||
          rafraichissement is! String ||
          rafraichissement.isEmpty) {
        throw const FormatException(
          'La réponse de connexion ne contient pas les jetons attendus.',
        );
      }

      await ref
          .read(stockageJetonsProvider)
          .enregistrerJetons(acces: acces, rafraichissement: rafraichissement);
      int? identifiantTontine;
      if (widget.jetonInvitation != null) {
        late final Response<Map<String, dynamic>> reponseAdhesion;
        try {
          reponseAdhesion = await api.post<Map<String, dynamic>>(
            'tontines/rejoindre/',
            data: {'jeton': widget.jetonInvitation},
          );
        } on DioException {
          if (mounted) {
            context.go(
              '/invitation/${Uri.encodeComponent(widget.jetonInvitation!)}',
            );
          }
          return;
        }
        final identifiant = reponseAdhesion.data?['tontine'];
        if (identifiant is num) identifiantTontine = identifiant.toInt();
      }
      if (mounted) {
        if (identifiantTontine != null) {
          context.go('/tontines/$identifiantTontine');
        } else {
          context.go('/tableau');
        }
      }
    } on DioException catch (erreur) {
      if (mounted) setState(() => _erreur = _messageErreur(erreur));
    } on FormatException catch (erreur) {
      if (mounted) setState(() => _erreur = erreur.message);
    } catch (erreur) {
      if (mounted) {
        setState(() => _erreur = 'La connexion a échoué : $erreur');
      }
    } finally {
      if (mounted) setState(() => _chargement = false);
    }
  }

  String _messageErreur(DioException erreur) {
    final donnees = erreur.response?.data;
    if (donnees is Map) {
      final message = donnees['erreur'] ?? donnees['detail'];
      if (message is String && message.isNotEmpty) return message;
      for (final valeur in donnees.values) {
        if (valeur is List && valeur.isNotEmpty && valeur.first is String) {
          return valeur.first as String;
        }
      }
    }
    if (erreur.response == null) {
      return 'Connexion au serveur impossible. Vérifiez votre réseau.';
    }
    return 'La demande a échoué. Vérifiez les informations et réessayez.';
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final accent = theme.colorScheme.primary;

    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          tooltip: 'Retour',
          onPressed: () => context.go('/'),
          icon: const Icon(Icons.arrow_back),
        ),
        title: const Text('Connexion sécurisée'),
      ),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 520),
            child: ListView(
              padding: const EdgeInsets.fromLTRB(24, 20, 24, 32),
              children: [
                Text(
                  _codeEnvoye ? 'Vérification' : 'Bienvenue sur Vakoa',
                  style: theme.textTheme.headlineMedium?.copyWith(
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  _codeEnvoye
                      ? 'Saisissez le code à 6 chiffres envoyé au ${_telephone.text}.'
                      : 'Saisissez votre numéro pour recevoir un code de connexion par SMS.',
                  style: theme.textTheme.bodyMedium?.copyWith(
                    color: Colors.white70,
                    height: 1.5,
                  ),
                ),
                const SizedBox(height: 24),
                TextField(
                  controller: _telephone,
                  enabled: !_codeEnvoye && !_chargement,
                  keyboardType: TextInputType.phone,
                  autofillHints: const [AutofillHints.telephoneNumber],
                  decoration: const InputDecoration(
                    labelText: 'Numéro de téléphone',
                    hintText: '+2376XXXXXXXX',
                    border: OutlineInputBorder(),
                    prefixIcon: Icon(Icons.phone_outlined),
                  ),
                ),
                if (_codeEnvoye) ...[
                  const SizedBox(height: 16),
                  TextField(
                    controller: _code,
                    enabled: !_chargement,
                    keyboardType: TextInputType.number,
                    maxLength: 6,
                    autofillHints: const [AutofillHints.oneTimeCode],
                    onChanged: (valeur) {
                      final code = valeur.replaceAll(RegExp(r'\D'), '');
                      if (code != valeur) {
                        final longueurCode = code.length > 6 ? 6 : code.length;
                        _code.value = TextEditingValue(
                          text: code.substring(0, longueurCode),
                          selection: TextSelection.collapsed(
                            offset: longueurCode,
                          ),
                        );
                      }
                    },
                    decoration: InputDecoration(
                      labelText: 'Code de vérification',
                      hintText: '••••••',
                      counterText: '',
                      border: const OutlineInputBorder(),
                      prefixIcon: Icon(Icons.lock_outline, color: accent),
                    ),
                  ),
                  const SizedBox(height: 14),
                  CheckboxListTile(
                    contentPadding: EdgeInsets.zero,
                    value: _consentementAccepte,
                    onChanged: _chargement
                        ? null
                        : (valeur) => setState(
                            () => _consentementAccepte = valeur ?? false,
                          ),
                    controlAffinity: ListTileControlAffinity.leading,
                    title: const Text(
                      'J’accepte les conditions d’utilisation et le traitement '
                      'de mes données (version v1).',
                      style: TextStyle(fontSize: 13, height: 1.4),
                    ),
                  ),
                  TextButton(
                    onPressed: _chargement
                        ? null
                        : () => setState(() {
                            _codeEnvoye = false;
                            _code.clear();
                            _consentementAccepte = false;
                            _confirmation = null;
                            _erreur = null;
                          }),
                    child: const Text('Modifier le numéro'),
                  ),
                ],
                if (_erreur != null) ...[
                  const SizedBox(height: 12),
                  _MessageConnexion(
                    message: _erreur!,
                    couleur: theme.colorScheme.error,
                    icone: Icons.error_outline,
                  ),
                ],
                if (_confirmation != null) ...[
                  const SizedBox(height: 12),
                  _MessageConnexion(
                    message: _confirmation!,
                    couleur: Colors.greenAccent,
                    icone: Icons.check_circle_outline,
                  ),
                ],
                const SizedBox(height: 20),
                FilledButton(
                  onPressed:
                      _chargement ||
                          (_codeEnvoye &&
                              (_code.text.length != 6 || !_consentementAccepte))
                      ? null
                      : _soumettre,
                  child: _chargement
                      ? const SizedBox(
                          width: 22,
                          height: 22,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : Text(
                          _codeEnvoye ? 'Vérifier le code' : 'Recevoir un code',
                        ),
                ),
                const SizedBox(height: 16),
                Text(
                  'Le code expire après 5 minutes. Vakoa ne collecte aucune donnée bancaire.',
                  textAlign: TextAlign.center,
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: Colors.white54,
                    height: 1.5,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _MessageConnexion extends StatelessWidget {
  const _MessageConnexion({
    required this.message,
    required this.couleur,
    required this.icone,
  });

  final String message;
  final Color couleur;
  final IconData icone;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: couleur.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: couleur.withValues(alpha: 0.35)),
      ),
      child: Row(
        children: [
          Icon(icone, color: couleur, size: 20),
          const SizedBox(width: 10),
          Expanded(
            child: Text(message, style: TextStyle(color: couleur)),
          ),
        ],
      ),
    );
  }
}
