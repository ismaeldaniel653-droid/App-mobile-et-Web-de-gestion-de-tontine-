import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../navigation/routeur_vakoa.dart';
import 'preference_couleur.dart';
import 'theme_vakoa.dart';

class ApplicationVakoa extends ConsumerWidget {
  const ApplicationVakoa({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final couleurAccent = ref.watch(couleurAccentProvider);
    final routeur = ref.watch(routeurVakoaProvider);

    return MaterialApp.router(
      title: 'Vakoa',
      theme: themeVakoa(couleurAccent),
      routerConfig: routeur,
      debugShowCheckedModeBanner: false,
    );
  }
}
