import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

class EcranSaisirInvitation extends StatefulWidget {
  const EcranSaisirInvitation({super.key});

  @override
  State<EcranSaisirInvitation> createState() => _EcranSaisirInvitationState();
}

class _EcranSaisirInvitationState extends State<EcranSaisirInvitation> {
  final _jeton = TextEditingController();

  @override
  void dispose() {
    _jeton.dispose();
    super.dispose();
  }

  void _continuer() {
    final jeton = _jeton.text.trim();
    if (jeton.isEmpty) return;
    context.push('/invitation/${Uri.encodeComponent(jeton)}');
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          onPressed: () => context.pop(),
          icon: const Icon(Icons.arrow_back),
        ),
        title: const Text('Rejoindre une tontine'),
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            const Text('Saisissez le jeton reçu du président de la tontine.'),
            const SizedBox(height: 18),
            TextField(
              controller: _jeton,
              decoration: const InputDecoration(
                labelText: 'Jeton d’invitation',
                border: OutlineInputBorder(),
              ),
              textInputAction: TextInputAction.go,
              onSubmitted: (_) => _continuer(),
            ),
            const SizedBox(height: 16),
            FilledButton(onPressed: _continuer, child: const Text('Continuer')),
          ],
        ),
      ),
    );
  }
}
