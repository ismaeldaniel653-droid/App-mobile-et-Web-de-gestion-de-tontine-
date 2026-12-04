import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../application/palette_vakoa.dart';
import '../application/preference_couleur.dart';

class EcranPersonnalisation extends ConsumerWidget {
  const EcranPersonnalisation({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final couleurChoisie = ref.watch(couleurAccentProvider);
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          tooltip: 'Retour',
          onPressed: () => context.pop(),
          icon: const Icon(Icons.arrow_back),
        ),
        title: const Text('Personnalisation'),
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
          children: [
            Text(
              'Choisissez votre couleur d’accent. Elle est enregistrée sur cet appareil.',
              style: theme.textTheme.bodyMedium?.copyWith(
                color: Colors.white70,
              ),
            ),
            const SizedBox(height: 22),
            Text(
              'Couleur d’accent',
              style: theme.textTheme.titleSmall?.copyWith(
                color: Colors.white70,
              ),
            ),
            const SizedBox(height: 14),
            GridView.builder(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              itemCount: teintesAccent.length,
              gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                crossAxisCount: 4,
                mainAxisSpacing: 12,
                crossAxisSpacing: 8,
                childAspectRatio: 0.9,
              ),
              itemBuilder: (context, index) {
                final teinte = teintesAccent[index];
                final selectionnee =
                    teinte.couleur.toARGB32() == couleurChoisie.toARGB32();

                return Semantics(
                  button: true,
                  selected: selectionnee,
                  label: 'Couleur ${teinte.nom}',
                  child: InkWell(
                    borderRadius: BorderRadius.circular(16),
                    onTap: () => _choisirCouleur(context, ref, teinte.couleur),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        AnimatedContainer(
                          duration: const Duration(milliseconds: 160),
                          width: 44,
                          height: 44,
                          decoration: BoxDecoration(
                            color: teinte.couleur,
                            shape: BoxShape.circle,
                            border: Border.all(
                              color: selectionnee
                                  ? Colors.white
                                  : Colors.transparent,
                              width: 2,
                            ),
                            boxShadow: selectionnee
                                ? [
                                    BoxShadow(
                                      color: teinte.couleur.withValues(
                                        alpha: 0.35,
                                      ),
                                      blurRadius: 12,
                                    ),
                                  ]
                                : null,
                          ),
                          child: selectionnee
                              ? const Icon(Icons.check, color: Colors.black)
                              : null,
                        ),
                        const SizedBox(height: 7),
                        Text(
                          teinte.nom,
                          style: theme.textTheme.bodySmall?.copyWith(
                            color: selectionnee ? Colors.white : Colors.white60,
                            fontWeight: selectionnee ? FontWeight.w700 : null,
                          ),
                        ),
                      ],
                    ),
                  ),
                );
              },
            ),
            const SizedBox(height: 10),
            Text(
              'Aperçu en direct',
              style: theme.textTheme.titleSmall?.copyWith(
                color: Colors.white70,
              ),
            ),
            const SizedBox(height: 10),
            Card(
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(18),
                side: BorderSide(color: couleurChoisie.withValues(alpha: 0.4)),
              ),
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Ma cotisation — cycle en cours',
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: Colors.white60,
                      ),
                    ),
                    const SizedBox(height: 9),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          '20 000 FCFA',
                          style: theme.textTheme.titleLarge?.copyWith(
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                        Flexible(
                          child: Container(
                            padding: const EdgeInsets.symmetric(
                              horizontal: 9,
                              vertical: 5,
                            ),
                            decoration: BoxDecoration(
                              color: couleurChoisie.withValues(alpha: 0.1),
                              borderRadius: BorderRadius.circular(20),
                              border: Border.all(
                                color: couleurChoisie.withValues(alpha: 0.4),
                              ),
                            ),
                            child: Text(
                              'Échéance dans 3 jours',
                              style: theme.textTheme.labelSmall?.copyWith(
                                color: couleurChoisie,
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 14),
                    ClipRRect(
                      borderRadius: BorderRadius.circular(8),
                      child: LinearProgressIndicator(
                        value: 0.73,
                        minHeight: 7,
                        backgroundColor: const Color(0xFF1E1E1E),
                        color: couleurChoisie,
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 18),
            FilledButton(
              onPressed: () => context.pop(),
              child: const Text('Continuer avec cette couleur'),
            ),
            const SizedBox(height: 10),
            OutlinedButton(
              onPressed: () =>
                  _choisirCouleur(context, ref, teintesAccent.first.couleur),
              child: const Text('Réinitialiser (couleur par défaut)'),
            ),
            const SizedBox(height: 14),
            Text(
              'Le thème reste noir et sombre. Seule la couleur d’accent change ; '
              'aucune préférence n’est envoyée au serveur.',
              textAlign: TextAlign.center,
              style: theme.textTheme.bodySmall?.copyWith(
                color: Colors.white54,
                height: 1.5,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _choisirCouleur(
    BuildContext context,
    WidgetRef ref,
    Color couleur,
  ) async {
    try {
      await ref.read(couleurAccentProvider.notifier).choisir(couleur);
    } catch (erreur) {
      if (!context.mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Impossible d’enregistrer la couleur : $erreur'),
        ),
      );
    }
  }
}
