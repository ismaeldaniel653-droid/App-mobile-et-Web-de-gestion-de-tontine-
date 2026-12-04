import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

class EcranAccueil extends StatelessWidget {
  const EcranAccueil({super.key});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final accent = theme.colorScheme.primary;

    return Scaffold(
      body: SafeArea(
        child: Align(
          alignment: Alignment.center,
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 560),
            child: ListView(
              shrinkWrap: true,
              padding: const EdgeInsets.fromLTRB(30, 32, 30, 24),
              children: [
                Center(
                  child: Container(
                    width: 96,
                    height: 96,
                    alignment: Alignment.center,
                    decoration: BoxDecoration(
                      gradient: const LinearGradient(
                        colors: [Color(0xFF1C1C1C), Color(0xFF0C0C0C)],
                      ),
                      border: Border.all(color: const Color(0xFF2E2E2E)),
                      borderRadius: BorderRadius.circular(26),
                    ),
                    child: Text(
                      'V',
                      style: theme.textTheme.displayMedium?.copyWith(
                        color: accent,
                        fontWeight: FontWeight.w900,
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 24),
                Text(
                  'Vakoa',
                  textAlign: TextAlign.center,
                  style: theme.textTheme.headlineLarge?.copyWith(
                    fontSize: 34,
                    fontWeight: FontWeight.w800,
                    letterSpacing: -0.4,
                  ),
                ),
                const SizedBox(height: 10),
                Text(
                  'L’infrastructure de confiance\ndes tontines et njangis.',
                  textAlign: TextAlign.center,
                  style: theme.textTheme.bodyLarge?.copyWith(
                    color: Colors.white70,
                    height: 1.55,
                  ),
                ),
                const SizedBox(height: 30),
                _Avantage(
                  icone: Icons.verified_user_outlined,
                  couleur: accent,
                  texte: 'Reçu horodaté et vérifiable pour chaque versement',
                ),
                const SizedBox(height: 14),
                _Avantage(
                  icone: Icons.handshake_outlined,
                  couleur: accent,
                  texte: 'Couverture collective des défaillances',
                ),
                const SizedBox(height: 14),
                _Avantage(
                  icone: Icons.query_stats_outlined,
                  couleur: accent,
                  texte: 'Mains multiples, enchères et intérêts suivis',
                ),
                const SizedBox(height: 30),
                FilledButton(
                  onPressed: () => context.push('/connexion'),
                  child: const Text('Se connecter ou créer un compte'),
                ),
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  onPressed: () => context.push('/personnalisation'),
                  icon: const Icon(Icons.palette_outlined),
                  label: const Text('Personnaliser ma couleur'),
                ),
                const SizedBox(height: 18),
                Text(
                  'En continuant, vous acceptez la politique de protection des données.',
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

class _Avantage extends StatelessWidget {
  const _Avantage({
    required this.icone,
    required this.couleur,
    required this.texte,
  });

  final IconData icone;
  final Color couleur;
  final String texte;

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icone, color: couleur, size: 20),
        const SizedBox(width: 12),
        Expanded(
          child: Text(texte, style: Theme.of(context).textTheme.bodyMedium),
        ),
      ],
    );
  }
}
