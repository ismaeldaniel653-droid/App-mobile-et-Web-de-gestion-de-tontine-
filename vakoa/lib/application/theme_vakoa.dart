import 'package:material_ui/material_ui.dart';

import 'palette_vakoa.dart';

const couleurFond = Color(0xFF000000);
const couleurSurface = Color(0xFF161616);
const couleurBordure = Color(0xFF2A2A2A);

ThemeData themeVakoa(Color couleurAccent) {
  final teinte = teintesAccent.firstWhere(
    (element) => element.couleur.toARGB32() == couleurAccent.toARGB32(),
    orElse: () => teintesAccent.first,
  );

  return ThemeData(
    useMaterial3: true,
    brightness: Brightness.dark,
    colorScheme:
        ColorScheme.fromSeed(
          seedColor: couleurAccent,
          brightness: Brightness.dark,
        ).copyWith(
          primary: couleurAccent,
          onPrimary: couleurFond,
          secondary: teinte.claire,
          surface: couleurSurface,
          outline: couleurBordure,
        ),
    scaffoldBackgroundColor: couleurFond,
    appBarTheme: const AppBarTheme(
      backgroundColor: couleurFond,
      foregroundColor: Colors.white,
      centerTitle: false,
    ),
    cardTheme: CardThemeData(
      color: couleurSurface,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(18),
        side: const BorderSide(color: couleurBordure),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: couleurAccent,
        foregroundColor: couleurFond,
        minimumSize: const Size.fromHeight(52),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
        textStyle: const TextStyle(fontWeight: FontWeight.w800),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: Colors.white,
        minimumSize: const Size.fromHeight(52),
        side: const BorderSide(color: couleurBordure),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      ),
    ),
  );
}
