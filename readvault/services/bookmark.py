"""
Bookmark Business Logic Service.

Encapsulates the business logic for bookmark operations,
coordinating between the database layer and content extraction.
"""

from readvault.models import database as db_ops
from readvault.utils import extractor


def add_bookmark(db, url, title=None, tags=None, folder='', fetch_content=True):
    """Add a new bookmark.

    If fetch_content is True, extracts content from the URL.
    If a bookmark with the same URL already exists, returns the existing one.

    Args:
        db: Database connection.
        url: URL to bookmark.
        title: Optional title override.
        tags: Optional list of tag names.
        folder: Optional folder name.
        fetch_content: Whether to extract content from the URL.

    Returns:
        dict: Bookmark data with 'id', 'title', 'is_new' keys.
    """
    # Check for duplicate URL
    existing = db_ops.get_bookmark_by_url(db, url)
    if existing:
        return {
            'id': existing['id'],
            'title': existing['title'],
            'is_new': False,
            'error': None,
        }

    # Extract content from URL
    if fetch_content:
        extracted = extractor.extract_content(url)
        if extracted.get('error'):
            # Still create bookmark even if extraction fails
            bookmark_title = title or url
            content = ''
            author = ''
            published_date = ''
            excerpt = ''
            thumbnail_url = ''
        else:
            bookmark_title = title or extracted.get('title', url)
            content = extracted.get('content', '')
            author = extracted.get('author', '')
            published_date = extracted.get('published_date', '')
            excerpt = extracted.get('excerpt', '')
            thumbnail_url = extracted.get('og_image', '')
    else:
        bookmark_title = title or url
        content = ''
        author = ''
        published_date = ''
        excerpt = ''
        thumbnail_url = ''

    # Create bookmark in database
    bookmark_id = db_ops.create_bookmark(
        db=db,
        url=url,
        title=bookmark_title,
        content=content,
        author=author,
        published_date=published_date,
        excerpt=excerpt,
        thumbnail_url=thumbnail_url,
        folder=folder,
    )

    # Add tags
    if tags:
        for tag_name in tags:
            if tag_name.strip():
                db_ops.add_tag_to_bookmark(db, bookmark_id, tag_name.strip())

    return {
        'id': bookmark_id,
        'title': bookmark_title,
        'is_new': True,
        'error': None,
    }


def add_bookmark_quick(db, url, title=None):
    """Quick-add a bookmark without fetching content.

    Useful for the browser extension where speed is important.

    Args:
        db: Database connection.
        url: URL to bookmark.
        title: Optional title.

    Returns:
        dict: Result with 'id', 'title', 'is_new', 'error'.
    """
    return add_bookmark(db, url, title=title, fetch_content=False)


def refresh_bookmark_content(db, bookmark_id):
    """Re-fetch and update content for an existing bookmark.

    Args:
        db: Database connection.
        bookmark_id: Bookmark ID to refresh.

    Returns:
        dict: Result with 'success' and 'error' keys.
    """
    bookmark = db_ops.get_bookmark(db, bookmark_id)
    if not bookmark:
        return {'success': False, 'error': 'Bookmark not found'}

    extracted = extractor.extract_content(bookmark['url'])
    if extracted.get('error'):
        return {'success': False, 'error': extracted['error']}

    db_ops.update_bookmark(
        db, bookmark_id,
        title=extracted.get('title', bookmark['title']),
        content=extracted.get('content', ''),
        author=extracted.get('author', ''),
        published_date=extracted.get('published_date', ''),
        excerpt=extracted.get('excerpt', ''),
        thumbnail_url=extracted.get('og_image', ''),
    )

    return {'success': True, 'error': None}


def get_bookmark_with_tags(db, bookmark_id):
    """Get a bookmark with its associated tags.

    Args:
        db: Database connection.
        bookmark_id: Bookmark ID.

    Returns:
        dict: Bookmark data with 'tags' list added.
    """
    bookmark = db_ops.get_bookmark(db, bookmark_id)
    if not bookmark:
        return None

    bookmark_dict = dict(bookmark)
    bookmark_dict['tags'] = db_ops.get_bookmark_tags(db, bookmark_id)
    return bookmark_dict


def get_bookmarks_with_tags(db, bookmarks):
    """Add tags to a list of bookmarks.

    Args:
        db: Database connection.
        bookmarks: List of bookmark Row objects.

    Returns:
        list: List of bookmark dicts with 'tags' added.
    """
    result = []
    for bookmark in bookmarks:
        bookmark_dict = dict(bookmark)
        bookmark_dict['tags'] = db_ops.get_bookmark_tags(db, bookmark['id'])
        result.append(bookmark_dict)
    return result


def search_bookmarks(db, query, page=1, per_page=25):
    """Search bookmarks with highlighted results.

    Args:
        db: Database connection.
        query: Search query.
        page: Page number.
        per_page: Items per page.

    Returns:
        dict: Search results with 'bookmarks', 'total', 'query', 'page'.
    """
    from readvault.utils.search import build_search_query, highlight_matches

    fts_query = build_search_query(query)
    if not fts_query:
        return {
            'bookmarks': [],
            'total': 0,
            'query': query,
            'page': page,
        }

    results, total = db_ops.search_bookmarks(db, fts_query, page, per_page)

    # Add tags and highlighted excerpts
    enriched = []
    for bookmark in results:
        bookmark_dict = dict(bookmark)
        bookmark_dict['tags'] = db_ops.get_bookmark_tags(db, bookmark['id'])
        bookmark_dict['highlighted_excerpt'] = highlight_matches(
            bookmark_dict.get('excerpt') or bookmark_dict.get('content', ''),
            query
        )
        enriched.append(bookmark_dict)

    return {
        'bookmarks': enriched,
        'total': total,
        'query': query,
        'page': page,
    }


def export_bookmarks(db, format='json'):
    """Export all bookmarks in the specified format.

    Args:
        db: Database connection.
        format: Export format ('json' or 'html').

    Returns:
        str: Exported data string.
    """
    import json

    bookmarks, _ = db_ops.list_bookmarks(db, archived=False, per_page=10000)
    bookmarks_with_tags = get_bookmarks_with_tags(db, bookmarks)

    if format == 'json':
        export_data = []
        for b in bookmarks_with_tags:
            export_data.append({
                'url': b['url'],
                'title': b['title'],
                'author': b.get('author', ''),
                'tags': [t['name'] for t in b.get('tags', [])],
                'folder': b.get('folder', ''),
                'created_at': b['created_at'],
                'excerpt': b.get('excerpt', ''),
            })
        return json.dumps(export_data, indent=2, ensure_ascii=False)

    elif format == 'html':
        lines = [
            '<!DOCTYPE html>',
            '<html><head><meta charset="utf-8">',
            '<title>ReadVault Bookmarks Export</title>',
            '</head><body>',
            '<h1>ReadVault Bookmarks Export</h1>',
            '<dl>',
        ]
        for b in bookmarks_with_tags:
            tags_html = ', '.join(f'<span>{t["name"]}</span>' for t in b.get('tags', []))
            lines.append(
                f'<dt><a href="{b["url"]}">{b["title"]}</a></dt>'
                f'<dd>{b.get("excerpt", "")} '
                f'[Tags: {tags_html}] '
                f'[Added: {b["created_at"]}]</dd>'
            )
        lines.extend(['</dl>', '</body></html>'])
        return '\n'.join(lines)

    return ''
