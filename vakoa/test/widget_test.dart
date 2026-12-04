import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:vakoa/api/stockage_jetons.dart';
import 'package:vakoa/application/application_vakoa.dart';
import 'package:vakoa/application/preference_couleur.dart';

class _StockageJetonsTest extends StockageJetons {
  @override
  Future<String?> lireJetonAcces() async => null;
}

void main() {
  testWidgets(
    'affiche l’accueil et enregistre la couleur choisie',
    (tester) async {
      SharedPreferences.setMockInitialValues({});
      final preferences = await SharedPreferences.getInstance();
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            preferencesProvider.overrideWithValue(preferences),
            stockageJetonsProvider.overrideWithValue(_StockageJetonsTest()),
          ],
          child: const ApplicationVakoa(),
        ),
      );

      expect(find.text('Vakoa'), findsOneWidget);
      expect(
        find.text('L’infrastructure de confiance\ndes tontines et njangis.'),
        findsOneWidget,
      );
      expect(find.text('Se connecter ou créer un compte'), findsOneWidget);

      await tester.tap(find.text('Personnaliser ma couleur'));
      await tester.pumpAndSettle();
      expect(find.text('Aperçu en direct'), findsOneWidget);

      await tester.tap(find.text('Bleu'));
      await tester.pumpAndSettle();

      const bleuVakoa = Color(0xFF3B82F6);
      expect(preferences.getInt('vakoa-accent'), bleuVakoa.toARGB32());
      final application = tester.widget<MaterialApp>(find.byType(MaterialApp));
      expect(application.theme!.colorScheme.primary, bleuVakoa);

      await tester.tap(find.text('Continuer avec cette couleur'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Se connecter ou créer un compte'));
      await tester.pumpAndSettle();
      expect(find.text('Bienvenue sur Vakoa'), findsOneWidget);
      expect(find.text('Recevoir un code'), findsOneWidget);
    },
  );
}
