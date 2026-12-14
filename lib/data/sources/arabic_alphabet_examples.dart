import '../models/arabic_letter.dart';
import 'arabic_alphabet_examples_part1.dart';
import 'arabic_alphabet_examples_part2.dart';

/// Verified Quranic metadata (Surah, Ayah, target word, and ayah excerpt)
/// for all 448 Arabic alphabet haraka audio examples.
class ArabicAlphabetExamples {
  ArabicAlphabetExamples._();

  static final Map<String, List<LetterExample>> _all = {
    ...arabicAlphabetExamplesPart1,
    ...arabicAlphabetExamplesPart2,
  };

  /// Returns all Quranic examples for [letterNumber] and [harakaType].
  static List<LetterExample> getFor(
    int letterNumber,
    LetterHarakaType harakaType,
  ) {
    return _all['${letterNumber}_${harakaType.folderName}'] ?? const [];
  }

  /// Returns a single 1-based [exampleNumber] for [letterNumber] and [harakaType].
  static LetterExample? getExample(
    int letterNumber,
    LetterHarakaType harakaType,
    int exampleNumber,
  ) {
    final list = getFor(letterNumber, harakaType);
    if (exampleNumber < 1 || exampleNumber > list.length) return null;
    return list[exampleNumber - 1];
  }
}
