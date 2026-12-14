import 'package:flutter/material.dart';
import '../../../core/theme/app_colors.dart';

/// Displays an Arabic Quranic ayah excerpt with [targetWord] highlighted.
class HighlightedAyahSnippet extends StatelessWidget {
  final String ayahSnippet;
  final String? targetWord;
  final double fontSize;
  final TextAlign textAlign;
  final Color? baseColor;
  final Color highlightColor;

  const HighlightedAyahSnippet({
    super.key,
    required this.ayahSnippet,
    this.targetWord,
    this.fontSize = 18,
    this.textAlign = TextAlign.center,
    this.baseColor,
    this.highlightColor = AppColors.accentLight,
  });

  @override
  Widget build(BuildContext context) {
    final normalColor = baseColor ??
        Theme.of(context).colorScheme.onSurface.withValues(alpha: 0.78);
    final baseStyle = TextStyle(
      fontFamily: 'Amiri',
      fontSize: fontSize,
      height: 1.7,
      color: normalColor,
    );

    final word = targetWord;
    if (word == null || word.isEmpty) {
      return Text(
        ayahSnippet,
        textDirection: TextDirection.rtl,
        textAlign: textAlign,
        style: baseStyle,
      );
    }

    final idx = ayahSnippet.indexOf(word);
    if (idx < 0) {
      return Text(
        ayahSnippet,
        textDirection: TextDirection.rtl,
        textAlign: textAlign,
        style: baseStyle,
      );
    }

    final before = ayahSnippet.substring(0, idx);
    final after = ayahSnippet.substring(idx + word.length);

    return RichText(
      textDirection: TextDirection.rtl,
      textAlign: textAlign,
      text: TextSpan(
        style: baseStyle,
        children: [
          if (before.isNotEmpty) TextSpan(text: before),
          TextSpan(
            text: word,
            style: baseStyle.copyWith(
              color: highlightColor,
              fontWeight: FontWeight.bold,
            ),
          ),
          if (after.isNotEmpty) TextSpan(text: after),
        ],
      ),
    );
  }
}
