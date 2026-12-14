import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:quran/quran.dart' as quran;
import 'package:rattil/data/models/arabic_letter.dart';
import 'package:rattil/data/models/memorization_settings.dart';
import 'package:rattil/data/sources/arabic_alphabet_data.dart';
import 'package:rattil/data/sources/arabic_alphabet_examples.dart';
import 'package:rattil/features/arabic_alphabet/widgets/highlighted_ayah_snippet.dart';
import 'package:rattil/features/player/widgets/letter_repetition_display_widget.dart';

void main() {
  group('Arabic Alphabet Quranic Examples & Metadata Tests', () {
    test('All 28 letters x 4 harakat have 4 verified Quranic examples with existing MP3s', () {
      int totalExamples = 0;

      for (final letter in ArabicAlphabetData.letters) {
        for (final harakaType in LetterHarakaType.values) {
          final examples = ArabicAlphabetExamples.getFor(letter.number, harakaType);
          expect(
            examples.length,
            equals(4),
            reason: 'Letter ${letter.number} (${letter.nameEnglish}) ${harakaType.folderName} must have 4 examples',
          );

          for (int i = 0; i < examples.length; i++) {
            final ex = examples[i];
            totalExamples++;
            expect(ex.exampleNumber, equals(i + 1));
            expect(ex.surahNumber, inInclusiveRange(1, 114));
            expect(ex.ayahNumber, greaterThanOrEqualTo(1));
            expect(ex.targetWord, isNotEmpty);
            expect(ex.ayahSnippet, contains(ex.targetWord));

            // Verify snippet exists verbatim in the canonical Quran verse
            final fullVerse = quran.getVerse(ex.surahNumber, ex.ayahNumber);
            expect(
              fullVerse,
              contains(ex.ayahSnippet),
              reason: '${letter.folderName}/${harakaType.folderName}/example_${i + 1}: snippet "${ex.ayahSnippet}" not found in ${ex.surahNumber}:${ex.ayahNumber}',
            );

            // Verify asset file exists on disk and is non-empty
            final file = File(ex.assetPath);
            expect(
              file.existsSync(),
              isTrue,
              reason: 'Missing asset file: ${ex.assetPath}',
            );
            expect(
              file.lengthSync(),
              greaterThan(1000),
              reason: 'Asset file too small/silent: ${ex.assetPath}',
            );
          }
        }
      }

      expect(totalExamples, equals(448));
    });

    test('getHarakaSequenceTracks and getLetterFullSequenceTracks attach Quranic metadata', () {
      final fullSeq = ArabicAlphabetData.getLetterFullSequenceTracks(21);
      // 1 name + 4 * (1 def + 4 examples + 3 transitions) = 33
      expect(fullSeq.length, equals(33));

      final examples = fullSeq.where((t) => t.isExample).toList();
      expect(examples.length, equals(16));
      for (final track in examples) {
        expect(track.exampleWord, isNotNull);
        expect(track.ayahSnippet, isNotNull);
        expect(track.exampleSurahName, isNotNull);
        expect(track.exampleSurahNumber, isNotNull);
        expect(track.exampleAyahNumber, isNotNull);
        expect(track.exampleReference, startsWith('سورة '));
      }
    });

    testWidgets('LetterRepetitionDisplayWidget displays Quranic snippet and reference for examples', (tester) async {
      final tracks = ArabicAlphabetData.getHarakaSequenceTracks(5, LetterHarakaType.kasra);
      final ex1 = tracks.firstWhere((t) => t.isExample && t.exampleNumber == 1);

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: LetterRepetitionDisplayWidget(
              track: ex1,
              currentSegment: 3,
              totalSegments: tracks.length,
              phase: HifzPhase.listening,
              hideVerses: false,
            ),
          ),
        ),
      );

      expect(find.byType(HighlightedAyahSnippet), findsOneWidget);
      expect(find.text(ex1.exampleReference!), findsOneWidget);
    });
  });
}
