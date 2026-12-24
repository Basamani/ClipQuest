import hashlib
import re
import unicodedata
from collections import Counter


# English stop words only.
# These are not applied to Indian-language words.
STOP_WORDS = {
    "the", "is", "a", "an", "and", "or", "to", "of",
    "in", "on", "for", "it", "this", "that", "are",
    "was", "with", "as", "by", "be", "from", "were",
    "has", "have", "had", "he", "she", "they", "them",
    "we", "you", "your", "their", "our", "but", "not",
    "can", "will", "would", "could", "about", "into",
    "i", "am", "been", "being", "do", "does", "did",
    "so", "if", "then", "than", "which", "who",
    "what", "when", "where", "why", "how"
}


def _clean_text(text):
    """Clean transcript text safely."""
    if not isinstance(text, str):
        return ""

    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _sentences(text):
    """Split English and Indian-language transcript sentences."""
    text = _clean_text(text)

    if not text:
        return []

    raw_sentences = re.split(
        r"(?<=[.!?।॥])\s*",
        text
    )

    sentences = []
    seen = set()

    for sentence in raw_sentences:
        sentence = sentence.strip()

        if len(sentence) < 5:
            continue

        normalized = sentence.casefold()

        if normalized not in seen:
            seen.add(normalized)
            sentences.append(sentence)

    return sentences


def _unicode_words(text):
    """Extract complete words, including Unicode combining marks."""
    words = []
    current = []

    for char in text:
        category = unicodedata.category(char)

        if category.startswith("L"):
            current.append(char)

        elif category.startswith("M") and current:
            current.append(char)

        else:
            if current:
                words.append("".join(current))
                current = []

    if current:
        words.append("".join(current))

    return words


def _keywords(text):
    """Extract keywords from English and Indian-language scripts."""
    words = _unicode_words(text.casefold())

    return [
        word for word in words
        if len(word) > 2
        and not (
            word.isascii()
            and word in STOP_WORDS
        )
    ]


def _sentence_score(sentence, frequencies):
    """Calculate a simple keyword-frequency score."""
    words = _keywords(sentence)

    if not words:
        return 0

    score = sum(
        frequencies.get(word, 0)
        for word in words
    )

    return score / (len(words) ** 0.5)


def generate_summary(text, max_sentences=5):
    """Generate an extractive summary from transcript sentences."""
    sentences = _sentences(text)

    if not sentences:
        return "No transcript text available."

    try:
        max_sentences = max(1, int(max_sentences))
    except (TypeError, ValueError):
        max_sentences = 5

    if len(sentences) <= max_sentences:
        return " ".join(sentences)

    frequencies = Counter(
        _keywords(" ".join(sentences))
    )

    scored_sentences = []

    for index, sentence in enumerate(sentences):
        score = _sentence_score(sentence, frequencies)

        scored_sentences.append(
            (score, index, sentence)
        )

    selected = sorted(
        scored_sentences,
        key=lambda item: item[0],
        reverse=True
    )[:max_sentences]

    # Restore the original sentence order.
    selected.sort(key=lambda item: item[1])

    return " ".join(
        item[2] for item in selected
    )


def generate_notes(text):
    """Generate notes from transcript sentences."""
    sentences = _sentences(text)

    if not sentences:
        return ["No transcript text available."]

    return [
        f"- {sentence}"
        for sentence in sentences
    ]


def _create_question(sentence):
    """Create a fill-in-the-blank question using Unicode words."""
    words = _unicode_words(sentence)

    if len(words) < 3:
        return None

    keywords = [
        word for word in words
        if len(word) > 2
        and not (
            word.isascii()
            and word.casefold() in STOP_WORDS
        )
    ]

    if not keywords:
        return None

    answer = max(keywords, key=len)

    # Replace only the first occurrence of the answer.
    position = sentence.find(answer)

    if position == -1:
        return None

    question_text = (
        sentence[:position]
        + "________"
        + sentence[position + len(answer):]
    )

    return {
        "question": question_text,
        "answer": answer
    }


def generate_flashcards(text, max_cards=10):
    """Generate basic fill-in-the-blank flashcards."""
    sentences = _sentences(text)
    cards = []

    try:
        max_cards = max(1, int(max_cards))
    except (TypeError, ValueError):
        max_cards = 10

    for sentence in sentences:
        card = _create_question(sentence)

        if card:
            cards.append(card)

        if len(cards) >= max_cards:
            break

    return cards


def _script_bucket(word):
    """Identify the primary script family so distractors stay in the same script."""
    for char in word:
        if unicodedata.category(char).startswith("L"):
            code = ord(char)
            if code < 128:
                return "latin"
            return code // 128
    return "other"


def _select_distractors(answer, sentence, sentence_index, candidate_entries, needed=3):
    """Select up to `needed` distinct, script-matched, context-nearby distractors."""
    answer_cf = answer.casefold()
    answer_bucket = _script_bucket(answer)
    answer_len = len(answer)
    sentence_words_cf = {w.casefold() for w in _unicode_words(sentence)}

    scored = []
    seen = {answer_cf}
    for word, src_idx, bucket in candidate_entries:
        word_cf = word.casefold()
        if word_cf in seen or word_cf in sentence_words_cf:
            continue
        if bucket != answer_bucket:
            continue
        seen.add(word_cf)
        distance = abs(src_idx - sentence_index)
        length_diff = abs(len(word) - answer_len)
        # Prefer nearby sentences (topical relevance) and comparable word length.
        scored.append((distance, length_diff, src_idx, word))

    scored.sort(key=lambda item: (item[0], item[1], item[2], item[3].casefold()))
    return [item[3] for item in scored[:needed]]


def _deterministic_shuffle(items, seed_text):
    """Order options consistently across Streamlit reruns without global randomness."""
    return sorted(
        items,
        key=lambda word: hashlib.sha256(f"{seed_text}:{word}".encode("utf-8")).hexdigest(),
    )


def generate_quiz(text, max_questions=10):
    """Generate up to `max_questions` 4-option (A-D) MCQs from transcript sentences.

    Returns an empty list if the transcript cannot supply four distinct options
    per question without duplicating or inventing choices.
    """
    sentences = _sentences(text)
    if not sentences:
        return []

    try:
        max_questions = max(1, int(max_questions))
    except (TypeError, ValueError):
        max_questions = 10

    # Collect unique keyword candidates across the transcript with source sentence index.
    candidate_entries = []
    seen_global = set()
    for src_idx, sentence in enumerate(sentences):
        for word in _keywords(sentence):
            word_cf = word.casefold()
            if word_cf not in seen_global:
                seen_global.add(word_cf)
                candidate_entries.append((word, src_idx, _script_bucket(word)))

    if len(candidate_entries) < 4:
        return []

    questions = []
    letters = ("A", "B", "C", "D")

    for src_idx, sentence in enumerate(sentences):
        base = _create_question(sentence)
        if not base:
            continue

        answer = base["answer"]
        distractors = _select_distractors(
            answer=answer,
            sentence=sentence,
            sentence_index=src_idx,
            candidate_entries=candidate_entries,
            needed=3,
        )
        # Never duplicate or invent options just to fill A-D.
        if len(distractors) < 3:
            continue

        choices = _deterministic_shuffle(
            [answer, *distractors],
            seed_text=f"{src_idx}:{base['question']}",
        )
        options = dict(zip(letters, choices))
        correct_letter = next(
            letter for letter, choice in options.items()
            if choice == answer
        )

        questions.append({
            "question": base["question"],
            "answer": answer,
            "options": options,
            "correct": correct_letter,
            "explanation": sentence,
        })

        if len(questions) >= max_questions:
            break

    return questions