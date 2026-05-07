"""
Full-Text Search Engine.

Provides search functionality using SQLite FTS5.
Supports searching across bookmark titles, content, and tags
with relevance ranking.
"""

import re
from collections import Counter


def build_search_query(query):
    """Build an FTS5-compatible search query from user input.

    Parses the user's search query and converts it into a valid
    FTS5 query string with proper escaping and syntax.

    Args:
        query: Raw user search query string.

    Returns:
        str: FTS5-compatible query string.
    """
    if not query or not query.strip():
        return None

    query = query.strip()

    # Check for advanced FTS5 syntax already present
    if any(op in query for op in ['AND ', 'OR ', 'NOT ', 'NEAR(', '"']):
        # User is using advanced syntax, just escape and pass through
        result = _escape_fts_query(query)
        return result if result else None

    # Split into terms
    terms = re.findall(r'"[^"]+"|\S+', query)

    if not terms:
        return None

    # Clean and escape terms
    cleaned_terms = []
    for term in terms:
        # Remove surrounding quotes
        if term.startswith('"') and term.endswith('"'):
            term = term[1:-1]
        # Remove special FTS5 characters
        term = _escape_fts_term(term)
        if term:
            cleaned_terms.append(term)

    if not cleaned_terms:
        return None

    # Build query: AND all terms for best relevance
    fts_query = ' '.join(cleaned_terms)
    return fts_query


def _escape_fts_term(term):
    """Escape a single search term for FTS5.

    Removes or escapes characters that have special meaning in FTS5.

    Args:
        term: Raw search term.

    Returns:
        str: Escaped search term safe for FTS5.
    """
    # Remove characters that break FTS5 syntax
    term = term.strip()
    term = term.replace('\\', '')
    term = term.replace('"', '')
    term = term.replace('*', '')
    term = term.replace('(', '')
    term = term.replace(')', '')
    term = term.replace(':', '')
    term = term.replace('^', '')
    term = term.replace('{', '')
    term = term.replace('}', '')
    term = term.replace('[', '')
    term = term.replace(']', '')
    term = term.replace('~', '')
    return term.strip()


def _escape_fts_query(query):
    """Escape an advanced FTS5 query.

    Args:
        query: FTS5 query string.

    Returns:
        str: Escaped query string.
    """
    # For advanced queries, just ensure basic safety
    query = query.replace('\\', '')
    return query.strip()


def highlight_matches(text, query, max_length=300):
    """Highlight search query matches in text.

    Wraps matching terms in <mark> tags for display.

    Args:
        text: Content text to search in.
        query: Search query string.
        max_length: Maximum length of the returned snippet.

    Returns:
        str: Text with matches highlighted, truncated to max_length.
    """
    if not text or not query:
        return text or ''

    # Extract search terms
    terms = re.findall(r'"[^"]+"|\S+', query)
    terms = [_escape_fts_term(t).lower() for t in terms if _escape_fts_term(t)]

    if not terms:
        return text[:max_length]

    # Find the best snippet (section with most term matches)
    text_lower = text.lower()
    words = text.split()
    window_size = max_length // 3

    best_start = 0
    best_count = 0

    # Slide a window across the text to find the densest match region
    for i in range(0, len(words), max(1, window_size // 2)):
        window = ' '.join(words[i:i + window_size]).lower()
        count = sum(1 for term in terms if term in window)
        if count > best_count:
            best_count = count
            best_start = i

    # Extract snippet
    snippet_words = words[best_start:best_start + window_size]
    snippet = ' '.join(snippet_words)

    # Add ellipsis if truncated
    prefix = '...' if best_start > 0 else ''
    suffix = '...' if best_start + window_size < len(words) else ''

    # Highlight matching terms
    for term in terms:
        # Case-insensitive replacement
        pattern = re.compile(re.escape(term), re.IGNORECASE)
        snippet = pattern.sub(lambda m: f'<mark>{m.group()}</mark>', snippet)

    return f'{prefix}{snippet}{suffix}'


def get_search_suggestions(db, query, limit=5):
    """Get search suggestions based on existing bookmarks.

    Suggests tags, titles, and folders that match the query prefix.

    Args:
        db: Database connection.
        query: Partial search query.
        limit: Maximum number of suggestions.

    Returns:
        list: Suggestion strings.
    """
    if not query or len(query) < 2:
        return []

    suggestions = []

    # Suggest matching tags
    tags = db.execute('''
        SELECT DISTINCT name FROM tags
        WHERE name LIKE ? LIMIT ?
    ''', (f'%{query}%', limit)).fetchall()
    for tag in tags:
        suggestions.append(f'tag:{tag["name"]}')

    # Suggest matching titles
    titles = db.execute('''
        SELECT DISTINCT title FROM bookmarks
        WHERE title LIKE ? LIMIT ?
    ''', (f'%{query}%', limit)).fetchall()
    for title in titles:
        if title['title']:
            suggestions.append(title['title'][:50])

    # Suggest matching folders
    folders = db.execute('''
        SELECT DISTINCT folder FROM bookmarks
        WHERE folder LIKE ? AND folder != '' LIMIT ?
    ''', (f'%{query}%', limit)).fetchall()
    for folder in folders:
        suggestions.append(f'folder:{folder["folder"]}')

    return suggestions[:limit]


def get_popular_terms(db, limit=10):
    """Get popular search terms from bookmark titles and tags.

    Extracts frequently occurring words from bookmark titles
    and tag names.

    Args:
        db: Database connection.
        limit: Maximum number of terms.

    Returns:
        list: (term, count) tuples.
    """
    # Get all titles and tags
    titles = db.execute('SELECT title FROM bookmarks').fetchall()
    tags = db.execute('SELECT name FROM tags').fetchall()

    # Common stop words to exclude
    stop_words = frozenset([
        'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
        'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
        'would', 'could', 'should', 'may', 'might', 'can', 'shall',
        'to', 'of', 'in', 'for', 'on', 'with', 'at', 'by', 'from',
        'as', 'into', 'through', 'during', 'before', 'after', 'above',
        'below', 'between', 'out', 'off', 'over', 'under', 'again',
        'further', 'then', 'once', 'here', 'there', 'when', 'where',
        'why', 'how', 'all', 'each', 'every', 'both', 'few', 'more',
        'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only',
        'own', 'same', 'so', 'than', 'too', 'very', 'just', 'and',
        'but', 'or', 'if', 'while', 'that', 'this', 'it', 'its',
        'my', 'your', 'his', 'her', 'our', 'their', 'what', 'which',
        'who', 'whom', 'these', 'those', 'am', 'about', 'up',
    ])

    word_counter = Counter()

    # Count words from titles
    for row in titles:
        words = re.findall(r'\b[a-zA-Z]{3,}\b', (row['title'] or '').lower())
        for word in words:
            if word not in stop_words:
                word_counter[word] += 1

    # Count tag names
    for row in tags:
        word_counter[row['name'].lower()] += 3  # Boost tag names

    return word_counter.most_common(limit)
