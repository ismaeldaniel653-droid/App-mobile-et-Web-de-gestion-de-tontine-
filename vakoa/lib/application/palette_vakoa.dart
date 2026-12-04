import 'package:material_ui/material_ui.dart';

class TeinteAccent {
  const TeinteAccent({
    required this.nom,
    required this.couleur,
    required this.claire,
  });

  final String nom;
  final Color couleur;
  final Color claire;
}

const teintesAccent = [
  TeinteAccent(
    nom: 'Or',
    couleur: Color(0xFFF2B705),
    claire: Color(0xFFFFD54D),
  ),
  TeinteAccent(
    nom: 'Rouge',
    couleur: Color(0xFFEF4444),
    claire: Color(0xFFFF7A7A),
  ),
  TeinteAccent(
    nom: 'Vert',
    couleur: Color(0xFF22C55E),
    claire: Color(0xFF5CE68C),
  ),
  TeinteAccent(
    nom: 'Bleu',
    couleur: Color(0xFF3B82F6),
    claire: Color(0xFF7FAEFF),
  ),
  TeinteAccent(
    nom: 'Violet',
    couleur: Color(0xFFA855F7),
    claire: Color(0xFFC08AFF),
  ),
  TeinteAccent(
    nom: 'Rose',
    couleur: Color(0xFFEC4899),
    claire: Color(0xFFFF7FBE),
  ),
  TeinteAccent(
    nom: 'Turquoise',
    couleur: Color(0xFF14B8A6),
    claire: Color(0xFF4FD9CE),
  ),
  TeinteAccent(
    nom: 'Orange',
    couleur: Color(0xFFF97316),
    claire: Color(0xFFFFA052),
  ),
];
