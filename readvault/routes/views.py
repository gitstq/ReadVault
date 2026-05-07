"""
Page View Routes.

Handles HTML page rendering for the ReadVault web interface.
"""

from flask import Blueprint, render_template, request, redirect, url_for, g, jsonify

from readvault.models import database as db_ops
from readvault.services import bookmark as bookmark_service


bp = Blueprint('views', __name__)


@bp.route('/')
def index():
    """Render the main bookmarks list page.

    Supports filtering by folder, tag, favorites, and archived status.

    Query Parameters:
        folder: Filter by folder name
        tag: Filter by tag name
        favorite: Show favorites only
        archived: Show archived bookmarks
        sort: Sort field
        order: Sort order
        page: Page number

    Returns:
        Rendered index.html template.
    """
    archived = request.args.get('archived', 'false').lower() == 'true'
    favorite = request.args.get('favorite', 'false').lower() == 'true'
    folder = request.args.get('folder', '')
    tag = request.args.get('tag', '')
    sort = request.args.get('sort', 'created_at')
    order = request.args.get('order', 'DESC')
    page = int(request.args.get('page', '1'))
    per_page = int(db_ops.get_setting(g.db, 'items_per_page', '25'))

    bookmarks, total = db_ops.list_bookmarks(
        g.db, archived=archived, favorite=favorite,
        folder=folder or None, tag=tag or None,
        sort=sort, order=order, page=page, per_page=per_page
    )

    bookmarks_with_tags = bookmark_service.get_bookmarks_with_tags(g.db, bookmarks)
    tags = db_ops.list_tags(g.db)
    folders = db_ops.list_folders(g.db)
    stats = db_ops.get_stats(g.db)
    site_title = db_ops.get_setting(g.db, 'site_title', 'ReadVault')

    total_pages = (total + per_page - 1) // per_page

    return render_template('index.html',
                           bookmarks=bookmarks_with_tags,
                           tags=tags,
                           folders=folders,
                           stats=stats,
                           site_title=site_title,
                           current_folder=folder,
                           current_tag=tag,
                           favorite=favorite,
                           archived=archived,
                           sort=sort,
                           order=order,
                           page=page,
                           total_pages=total_pages,
                           total=total)


@bp.route('/add', methods=['GET', 'POST'])
def add():
    """Render the add bookmark page and handle form submission.

    GET: Renders the add.html template.
    POST: Creates a new bookmark from form data.

    Form Fields:
        url: URL to bookmark (required)
        title: Optional title override
        tags: Comma-separated tag names
        folder: Optional folder name

    Returns:
        Rendered add.html template or redirect to index.
    """
    if request.method == 'POST':
        url = request.form.get('url', '').strip()
        title = request.form.get('title', '').strip()
        tags_str = request.form.get('tags', '').strip()
        folder = request.form.get('folder', '').strip()

        if not url:
            return render_template('add.html', error='URL is required',
                                   tags=db_ops.list_tags(g.db),
                                   folders=db_ops.list_folders(g.db))

        tags = [t.strip() for t in tags_str.split(',') if t.strip()]

        result = bookmark_service.add_bookmark(
            g.db, url, title=title or None, tags=tags, folder=folder
        )

        if result['is_new']:
            return redirect(url_for('views.read', bookmark_id=result['id']))
        else:
            return render_template('add.html',
                                   error=f'Bookmark already exists: {result["title"]}',
                                   tags=db_ops.list_tags(g.db),
                                   folders=db_ops.list_folders(g.db))

    return render_template('add.html',
                           tags=db_ops.list_tags(g.db),
                           folders=db_ops.list_folders(g.db))


@bp.route('/read/<int:bookmark_id>')
def read(bookmark_id):
    """Render the reading page for a bookmark.

    Args:
        bookmark_id: Bookmark ID.

    Returns:
        Rendered read.html template with bookmark content.
    """
    bookmark = bookmark_service.get_bookmark_with_tags(g.db, bookmark_id)
    if not bookmark:
        return redirect(url_for('views.index'))

    highlights = db_ops.get_highlights(g.db, bookmark_id)
    site_title = db_ops.get_setting(g.db, 'site_title', 'ReadVault')

    return render_template('read.html',
                           bookmark=bookmark,
                           highlights=highlights,
                           site_title=site_title)


@bp.route('/highlights')
def highlights():
    """Render the highlights overview page.

    Shows all highlights across all bookmarks.

    Returns:
        Rendered highlights.html template.
    """
    # Get all bookmarks with their highlights
    bookmarks, _ = db_ops.list_bookmarks(g.db, archived=False, per_page=1000)

    all_highlights = []
    for bookmark in bookmarks:
        bm_highlights = db_ops.get_highlights(g.db, bookmark['id'])
        for h in bm_highlights:
            all_highlights.append({
                'highlight': dict(h),
                'bookmark': dict(bookmark),
            })

    # Sort by highlight creation date (newest first)
    all_highlights.sort(key=lambda x: x['highlight']['created_at'], reverse=True)

    site_title = db_ops.get_setting(g.db, 'site_title', 'ReadVault')

    return render_template('highlights.html',
                           highlights=all_highlights,
                           site_title=site_title)


@bp.route('/tags')
def tags():
    """Render the tags management page.

    Returns:
        Rendered tags.html template with all tags.
    """
    tags = db_ops.list_tags(g.db)
    site_title = db_ops.get_setting(g.db, 'site_title', 'ReadVault')

    return render_template('tags.html',
                           tags=tags,
                           site_title=site_title)


@bp.route('/search')
def search():
    """Render the search page and perform search.

    Query Parameters:
        q: Search query

    Returns:
        Rendered search.html template with results.
    """
    query = request.args.get('q', '').strip()
    page = int(request.args.get('page', '1'))
    per_page = int(db_ops.get_setting(g.db, 'items_per_page', '25'))

    results = {
        'bookmarks': [],
        'total': 0,
        'query': query,
        'page': page,
    }

    if query:
        results = bookmark_service.search_bookmarks(g.db, query, page, per_page)

    from readvault.utils.search import get_popular_terms
    popular_terms = get_popular_terms(g.db)
    site_title = db_ops.get_setting(g.db, 'site_title', 'ReadVault')

    return render_template('search.html',
                           results=results,
                           popular_terms=popular_terms,
                           site_title=site_title)


@bp.route('/settings')
def settings():
    """Render the settings page.

    Returns:
        Rendered settings.html template with current settings.
    """
    settings_data = {
        'theme': db_ops.get_setting(g.db, 'theme', 'light'),
        'items_per_page': db_ops.get_setting(g.db, 'items_per_page', '25'),
        'auto_archive_days': db_ops.get_setting(g.db, 'auto_archive_days', '0'),
        'site_title': db_ops.get_setting(g.db, 'site_title', 'ReadVault'),
    }
    site_title = settings_data['site_title']

    return render_template('settings.html',
                           settings=settings_data,
                           site_title=site_title)


@bp.route('/rss')
def rss():
    """Generate RSS feed of recent bookmarks.

    Returns:
        RSS XML response.
    """
    from flask import make_response

    bookmarks = db_ops.get_recent_bookmarks(g.db, limit=20)
    site_title = db_ops.get_setting(g.db, 'site_title', 'ReadVault')
    site_url = request.url_root

    # Build bookmark items with tags
    items = []
    for bookmark in bookmarks:
        tags = db_ops.get_bookmark_tags(g.db, bookmark['id'])
        items.append({
            'bookmark': dict(bookmark),
            'tags': [dict(t) for t in tags],
        })

    xml_content = render_template('rss.xml',
                                  items=items,
                                  site_title=site_title,
                                  site_url=site_url)

    response = make_response(xml_content)
    response.headers['Content-Type'] = 'application/xml; charset=utf-8'
    return response


@bp.route('/bookmarklet')
def bookmarklet():
    """Generate a bookmarklet JavaScript snippet.

    Returns:
        HTML page with bookmarklet code.
    """
    site_url = request.url_root.rstrip('/')
    bookmarklet_code = f"javascript:void(window.open('{site_url}/add?url='+encodeURIComponent(location.href)+'&title='+encodeURIComponent(document.title),'_blank'))"

    return render_template('add.html',
                           bookmarklet_code=bookmarklet_code,
                           tags=db_ops.list_tags(g.db),
                           folders=db_ops.list_folders(g.db))
