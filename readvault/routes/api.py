"""
REST API Routes.

Provides JSON API endpoints for bookmark management, search,
tags, highlights, and settings operations.
"""

import json
from functools import wraps

from flask import Blueprint, request, jsonify, g, current_app

from readvault.models import database as db_ops
from readvault.services import bookmark as bookmark_service


bp = Blueprint('api', __name__, url_prefix='/api')


def api_response(data=None, error=None, status=200):
    """Create a standardized API response.

    Args:
        data: Response data dict or list.
        error: Error message string.
        status: HTTP status code.

    Returns:
        tuple: (json_response, status_code)
    """
    response = {'success': error is None}
    if data is not None:
        response['data'] = data
    if error is not None:
        response['error'] = error
    return jsonify(response), status


def require_json(f):
    """Decorator to require JSON content type.

    Args:
        f: View function to wrap.

    Returns:
        Wrapped function that validates JSON content type.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not request.is_json:
            return api_response(error='Content-Type must be application/json', status=400)
        return f(*args, **kwargs)
    return decorated_function


# --- Bookmark API ---

@bp.route('/bookmarks', methods=['GET'])
def api_list_bookmarks():
    """List bookmarks with optional filtering.

    Query Parameters:
        archived: 'true' to include archived (default: false)
        favorite: 'true' for favorites only
        folder: Filter by folder name
        tag: Filter by tag name
        sort: Sort field (created_at, title, reading_time)
        order: Sort order (ASC, DESC)
        page: Page number (default: 1)
        per_page: Items per page (default: 25)

    Returns:
        JSON response with bookmarks list and pagination info.
    """
    archived = request.args.get('archived', 'false').lower() == 'true'
    favorite = request.args.get('favorite', 'false').lower() == 'true'
    folder = request.args.get('folder', '')
    tag = request.args.get('tag', '')
    sort = request.args.get('sort', 'created_at')
    order = request.args.get('order', 'DESC')
    page = int(request.args.get('page', '1'))
    per_page = min(int(request.args.get('per_page', '25')), 100)

    bookmarks, total = db_ops.list_bookmarks(
        g.db, archived=archived, favorite=favorite,
        folder=folder or None, tag=tag or None,
        sort=sort, order=order,
        page=page, per_page=per_page
    )

    bookmarks_with_tags = bookmark_service.get_bookmarks_with_tags(g.db, bookmarks)

    total_pages = (total + per_page - 1) // per_page

    return api_response(data={
        'bookmarks': bookmarks_with_tags,
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': total,
            'total_pages': total_pages,
        }
    })


@bp.route('/bookmarks', methods=['POST'])
@require_json
def api_add_bookmark():
    """Add a new bookmark.

    Request Body (JSON):
        url: URL to bookmark (required)
        title: Optional title override
        tags: Optional list of tag names
        folder: Optional folder name
        fetch_content: Whether to extract content (default: true)

    Returns:
        JSON response with created bookmark data.
    """
    data = request.get_json()
    url = data.get('url', '').strip()

    if not url:
        return api_response(error='URL is required', status=400)

    title = data.get('title', '').strip() or None
    tags = data.get('tags', [])
    folder = data.get('folder', '').strip()
    fetch_content = data.get('fetch_content', True)

    result = bookmark_service.add_bookmark(
        g.db, url, title=title, tags=tags,
        folder=folder, fetch_content=fetch_content
    )

    if result.get('error'):
        return api_response(error=result['error'], status=500)

    status_code = 201 if result['is_new'] else 200
    return api_response(data=result, status=status_code)


@bp.route('/bookmarks/<int:bookmark_id>', methods=['GET'])
def api_get_bookmark(bookmark_id):
    """Get a single bookmark with tags and highlights.

    Args:
        bookmark_id: Bookmark ID.

    Returns:
        JSON response with bookmark data.
    """
    bookmark = bookmark_service.get_bookmark_with_tags(g.db, bookmark_id)
    if not bookmark:
        return api_response(error='Bookmark not found', status=404)

    # Include highlights
    bookmark['highlights'] = db_ops.get_highlights(g.db, bookmark_id)

    return api_response(data=bookmark)


@bp.route('/bookmarks/<int:bookmark_id>', methods=['PUT'])
@require_json
def api_update_bookmark(bookmark_id):
    """Update a bookmark.

    Args:
        bookmark_id: Bookmark ID.

    Request Body (JSON):
        title: New title
        url: New URL
        folder: New folder
        tags: New list of tag names (replaces existing)

    Returns:
        JSON response with updated bookmark data.
    """
    bookmark = db_ops.get_bookmark(g.db, bookmark_id)
    if not bookmark:
        return api_response(error='Bookmark not found', status=404)

    data = request.get_json()
    updates = {}

    if 'title' in data:
        updates['title'] = data['title']
    if 'url' in data:
        updates['url'] = data['url']
    if 'folder' in data:
        updates['folder'] = data['folder']

    if updates:
        db_ops.update_bookmark(g.db, bookmark_id, **updates)

    # Handle tag replacement
    if 'tags' in data:
        # Remove existing tags
        existing_tags = db_ops.get_bookmark_tags(g.db, bookmark_id)
        for tag in existing_tags:
            db_ops.remove_tag_from_bookmark(g.db, bookmark_id, tag['id'])
        # Add new tags
        for tag_name in data['tags']:
            if tag_name.strip():
                db_ops.add_tag_to_bookmark(g.db, bookmark_id, tag_name.strip())

    return api_response(data={
        'id': bookmark_id,
        'updated': True
    })


@bp.route('/bookmarks/<int:bookmark_id>', methods=['DELETE'])
def api_delete_bookmark(bookmark_id):
    """Delete a bookmark.

    Args:
        bookmark_id: Bookmark ID.

    Returns:
        JSON response confirming deletion.
    """
    bookmark = db_ops.get_bookmark(g.db, bookmark_id)
    if not bookmark:
        return api_response(error='Bookmark not found', status=404)

    db_ops.delete_bookmark(g.db, bookmark_id)
    return api_response(data={'deleted': True})


@bp.route('/bookmarks/<int:bookmark_id>/archive', methods=['POST'])
def api_toggle_archive(bookmark_id):
    """Toggle archive status of a bookmark.

    Args:
        bookmark_id: Bookmark ID.

    Returns:
        JSON response with new archive status.
    """
    new_status = db_ops.toggle_archive(g.db, bookmark_id)
    if new_status is False and not db_ops.get_bookmark(g.db, bookmark_id):
        return api_response(error='Bookmark not found', status=404)

    return api_response(data={'is_archived': new_status})


@bp.route('/bookmarks/<int:bookmark_id>/favorite', methods=['POST'])
def api_toggle_favorite(bookmark_id):
    """Toggle favorite status of a bookmark.

    Args:
        bookmark_id: Bookmark ID.

    Returns:
        JSON response with new favorite status.
    """
    new_status = db_ops.toggle_favorite(g.db, bookmark_id)
    if new_status is False and not db_ops.get_bookmark(g.db, bookmark_id):
        return api_response(error='Bookmark not found', status=404)

    return api_response(data={'is_favorite': new_status})


@bp.route('/bookmarks/<int:bookmark_id>/refresh', methods=['POST'])
def api_refresh_bookmark(bookmark_id):
    """Re-fetch content for a bookmark.

    Args:
        bookmark_id: Bookmark ID.

    Returns:
        JSON response with refresh result.
    """
    result = bookmark_service.refresh_bookmark_content(g.db, bookmark_id)
    if not result['success']:
        return api_response(error=result['error'], status=500)

    return api_response(data={'refreshed': True})


# --- Search API ---

@bp.route('/search', methods=['GET'])
def api_search():
    """Search bookmarks using full-text search.

    Query Parameters:
        q: Search query (required)
        page: Page number (default: 1)
        per_page: Items per page (default: 25)

    Returns:
        JSON response with search results.
    """
    query = request.args.get('q', '').strip()
    page = int(request.args.get('page', '1'))
    per_page = min(int(request.args.get('per_page', '25')), 100)

    if not query:
        return api_response(error='Search query is required', status=400)

    results = bookmark_service.search_bookmarks(g.db, query, page, per_page)

    return api_response(data=results)


@bp.route('/search/suggestions', methods=['GET'])
def api_search_suggestions():
    """Get search suggestions.

    Query Parameters:
        q: Partial query string (minimum 2 characters)

    Returns:
        JSON response with suggestion list.
    """
    from readvault.utils.search import get_search_suggestions

    query = request.args.get('q', '').strip()
    suggestions = get_search_suggestions(g.db, query)

    return api_response(data={'suggestions': suggestions})


# --- Tags API ---

@bp.route('/tags', methods=['GET'])
def api_list_tags():
    """List all tags with bookmark counts.

    Returns:
        JSON response with tags list.
    """
    tags = db_ops.list_tags(g.db)
    return api_response(data={'tags': [dict(t) for t in tags]})


@bp.route('/tags', methods=['POST'])
@require_json
def api_create_tag():
    """Create a new tag.

    Request Body (JSON):
        name: Tag name (required)
        color: Tag color hex code (default: '#6366f1')

    Returns:
        JSON response with created tag data.
    """
    data = request.get_json()
    name = data.get('name', '').strip()

    if not name:
        return api_response(error='Tag name is required', status=400)

    color = data.get('color', '#6366f1')
    tag_id = db_ops.create_tag(g.db, name, color)

    return api_response(data={'id': tag_id, 'name': name, 'color': color}, status=201)


@bp.route('/tags/<int:tag_id>', methods=['PUT'])
@require_json
def api_update_tag(tag_id):
    """Update a tag.

    Args:
        tag_id: Tag ID.

    Request Body (JSON):
        name: New tag name (optional)
        color: New tag color (optional)

    Returns:
        JSON response with updated tag data.
    """
    tag = db_ops.get_tag(g.db, tag_id)
    if not tag:
        return api_response(error='Tag not found', status=404)

    data = request.get_json()
    db_ops.update_tag(g.db, tag_id,
                      name=data.get('name'),
                      color=data.get('color'))

    return api_response(data={'updated': True})


@bp.route('/tags/<int:tag_id>', methods=['DELETE'])
def api_delete_tag(tag_id):
    """Delete a tag.

    Args:
        tag_id: Tag ID.

    Returns:
        JSON response confirming deletion.
    """
    tag = db_ops.get_tag(g.db, tag_id)
    if not tag:
        return api_response(error='Tag not found', status=404)

    db_ops.delete_tag(g.db, tag_id)
    return api_response(data={'deleted': True})


@bp.route('/bookmarks/<int:bookmark_id>/tags', methods=['POST'])
@require_json
def api_add_tag_to_bookmark(bookmark_id):
    """Add a tag to a bookmark.

    Args:
        bookmark_id: Bookmark ID.

    Request Body (JSON):
        name: Tag name (required)
        color: Tag color (optional)

    Returns:
        JSON response with tag data.
    """
    bookmark = db_ops.get_bookmark(g.db, bookmark_id)
    if not bookmark:
        return api_response(error='Bookmark not found', status=404)

    data = request.get_json()
    name = data.get('name', '').strip()

    if not name:
        return api_response(error='Tag name is required', status=400)

    color = data.get('color')
    tag_id = db_ops.add_tag_to_bookmark(g.db, bookmark_id, name, color)

    return api_response(data={'tag_id': tag_id, 'name': name})


@bp.route('/bookmarks/<int:bookmark_id>/tags/<int:tag_id>', methods=['DELETE'])
def api_remove_tag_from_bookmark(bookmark_id, tag_id):
    """Remove a tag from a bookmark.

    Args:
        bookmark_id: Bookmark ID.
        tag_id: Tag ID.

    Returns:
        JSON response confirming removal.
    """
    db_ops.remove_tag_from_bookmark(g.db, bookmark_id, tag_id)
    return api_response(data={'removed': True})


# --- Highlights API ---

@bp.route('/bookmarks/<int:bookmark_id>/highlights', methods=['GET'])
def api_get_highlights(bookmark_id):
    """Get all highlights for a bookmark.

    Args:
        bookmark_id: Bookmark ID.

    Returns:
        JSON response with highlights list.
    """
    highlights = db_ops.get_highlights(g.db, bookmark_id)
    return api_response(data={'highlights': [dict(h) for h in highlights]})


@bp.route('/bookmarks/<int:bookmark_id>/highlights', methods=['POST'])
@require_json
def api_create_highlight(bookmark_id):
    """Create a highlight on a bookmark.

    Args:
        bookmark_id: Bookmark ID.

    Request Body (JSON):
        text: Highlighted text (required)
        color: Highlight color (default: '#fbbf24')
        note: Optional note
        start_offset: Start position in content
        end_offset: End position in content

    Returns:
        JSON response with created highlight data.
    """
    bookmark = db_ops.get_bookmark(g.db, bookmark_id)
    if not bookmark:
        return api_response(error='Bookmark not found', status=404)

    data = request.get_json()
    text = data.get('text', '').strip()

    if not text:
        return api_response(error='Highlighted text is required', status=400)

    highlight_id = db_ops.create_highlight(
        db=g.db,
        bookmark_id=bookmark_id,
        text=text,
        color=data.get('color', '#fbbf24'),
        note=data.get('note', ''),
        start_offset=data.get('start_offset', 0),
        end_offset=data.get('end_offset', 0),
    )

    return api_response(data={
        'id': highlight_id,
        'text': text,
        'color': data.get('color', '#fbbf24'),
    }, status=201)


@bp.route('/highlights/<int:highlight_id>', methods=['PUT'])
@require_json
def api_update_highlight(highlight_id):
    """Update a highlight's note.

    Args:
        highlight_id: Highlight ID.

    Request Body (JSON):
        note: New note text

    Returns:
        JSON response confirming update.
    """
    data = request.get_json()
    db_ops.update_highlight_note(g.db, highlight_id, data.get('note', ''))

    return api_response(data={'updated': True})


@bp.route('/highlights/<int:highlight_id>', methods=['DELETE'])
def api_delete_highlight(highlight_id):
    """Delete a highlight.

    Args:
        highlight_id: Highlight ID.

    Returns:
        JSON response confirming deletion.
    """
    db_ops.delete_highlight(g.db, highlight_id)
    return api_response(data={'deleted': True})


# --- Folders API ---

@bp.route('/folders', methods=['GET'])
def api_list_folders():
    """List all folders with bookmark counts.

    Returns:
        JSON response with folders list.
    """
    folders = db_ops.list_folders(g.db)
    return api_response(data={'folders': [dict(f) for f in folders]})


# --- Settings API ---

@bp.route('/settings', methods=['GET'])
def api_get_settings():
    """Get all settings.

    Returns:
        JSON response with settings dict.
    """
    settings = {}
    for key in ['theme', 'items_per_page', 'auto_archive_days', 'site_title']:
        settings[key] = db_ops.get_setting(g.db, key)
    return api_response(data=settings)


@bp.route('/settings', methods=['PUT'])
@require_json
def api_update_settings():
    """Update settings.

    Request Body (JSON):
        theme: 'light' or 'dark'
        items_per_page: Number of items per page
        auto_archive_days: Days before auto-archiving (0 to disable)
        site_title: Site title

    Returns:
        JSON response confirming update.
    """
    data = request.get_json()
    allowed_keys = {'theme', 'items_per_page', 'auto_archive_days', 'site_title'}

    for key, value in data.items():
        if key in allowed_keys:
            db_ops.set_setting(g.db, key, str(value))

    return api_response(data={'updated': True})


# --- Stats API ---

@bp.route('/stats', methods=['GET'])
def api_get_stats():
    """Get bookmark statistics.

    Returns:
        JSON response with statistics.
    """
    stats = db_ops.get_stats(g.db)
    return api_response(data=stats)


# --- Export API ---

@bp.route('/export', methods=['GET'])
def api_export():
    """Export bookmarks.

    Query Parameters:
        format: Export format ('json' or 'html', default: 'json')

    Returns:
        Exported data file.
    """
    export_format = request.args.get('format', 'json')

    if export_format not in ('json', 'html'):
        return api_response(error='Invalid format. Use "json" or "html"', status=400)

    content = bookmark_service.export_bookmarks(g.db, format=export_format)

    if export_format == 'json':
        return current_app.response_class(
            response=content,
            status=200,
            mimetype='application/json',
            headers={'Content-Disposition': 'attachment; filename=readvault_export.json'}
        )
    else:
        return current_app.response_class(
            response=content,
            status=200,
            mimetype='text/html',
            headers={'Content-Disposition': 'attachment; filename=readvault_export.html'}
        )


# --- Quick Add API (for browser extension) ---

@bp.route('/quick-add', methods=['POST'])
@require_json
def api_quick_add():
    """Quick-add a bookmark without fetching content.

    Optimized for browser extension use where speed is critical.

    Request Body (JSON):
        url: URL to bookmark (required)
        title: Page title (optional)

    Returns:
        JSON response with bookmark data.
    """
    data = request.get_json()
    url = data.get('url', '').strip()

    if not url:
        return api_response(error='URL is required', status=400)

    title = data.get('title', '').strip() or None
    result = bookmark_service.add_bookmark_quick(g.db, url, title)

    return api_response(data=result, status=201 if result['is_new'] else 200)
