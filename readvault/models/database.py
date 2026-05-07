"""
ReadVault Database Models.

Provides database initialization and data access operations
for all entities using SQLite.
"""

import os
import sqlite3
import click


DATABASE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'readvault.db')


def get_db():
    """Get a database connection.

    Used outside of request context (e.g., CLI commands).

    Returns:
        sqlite3.Connection: Database connection with row factory.
    """
    db = sqlite3.connect(DATABASE_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def init_db():
    """CLI command to initialize the database.

    Clears existing data and creates fresh tables.
    """
    db = get_db()
    db.executescript('''
        DROP TABLE IF EXISTS highlights;
        DROP TABLE IF EXISTS bookmark_tags;
        DROP TABLE IF EXISTS tags;
        DROP TABLE IF EXISTS bookmarks;
        DROP TABLE IF EXISTS settings;
        DROP TABLE IF EXISTS bookmarks_fts;
        DROP TRIGGER IF EXISTS bookmarks_ai;
        DROP TRIGGER IF EXISTS bookmarks_ad;
        DROP TRIGGER IF EXISTS bookmarks_au;
    ''')

    # Re-import and run schema creation
    from readvault.app import init_db_schema
    init_db_schema(db)
    db.close()
    click.echo('Initialized the database.')


# --- Bookmark Operations ---

def create_bookmark(db, url, title='', content='', author='', published_date='',
                    excerpt='', favicon_url='', thumbnail_url='', folder=''):
    """Create a new bookmark.

    Args:
        db: Database connection.
        url: URL of the bookmarked page.
        title: Page title.
        content: Extracted full text content.
        author: Author name.
        published_date: Publication date string.
        excerpt: Short excerpt/summary.
        favicon_url: URL of the favicon.
        thumbnail_url: URL of the thumbnail image.
        folder: Folder name for organization.

    Returns:
        int: ID of the created bookmark.
    """
    word_count = len((content or '').split())
    reading_time = max(1, word_count // 200)

    cursor = db.execute('''
        INSERT INTO bookmarks (url, title, content, author, published_date,
                               excerpt, favicon_url, thumbnail_url, reading_time, folder)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (url, title, content, author, published_date,
          excerpt, favicon_url, thumbnail_url, reading_time, folder))
    db.commit()
    return cursor.lastrowid


def get_bookmark(db, bookmark_id):
    """Get a single bookmark by ID.

    Args:
        db: Database connection.
        bookmark_id: Bookmark ID.

    Returns:
        sqlite3.Row or None: Bookmark data.
    """
    return db.execute('SELECT * FROM bookmarks WHERE id = ?', (bookmark_id,)).fetchone()


def get_bookmark_by_url(db, url):
    """Get a bookmark by URL.

    Args:
        db: Database connection.
        url: URL to search for.

    Returns:
        sqlite3.Row or None: Bookmark data.
    """
    return db.execute('SELECT * FROM bookmarks WHERE url = ?', (url,)).fetchone()


def update_bookmark(db, bookmark_id, **kwargs):
    """Update bookmark fields.

    Args:
        db: Database connection.
        bookmark_id: Bookmark ID.
        **kwargs: Fields to update.

    Returns:
        bool: True if updated successfully.
    """
    if not kwargs:
        return False

    # Recalculate reading time if content changed
    if 'content' in kwargs:
        word_count = len((kwargs['content'] or '').split())
        kwargs['reading_time'] = max(1, word_count // 200)

    kwargs['updated_at'] = 'CURRENT_TIMESTAMP'
    fields = ', '.join(f'{k} = ?' for k in kwargs)
    values = list(kwargs.values()) + [bookmark_id]

    db.execute(f'UPDATE bookmarks SET {fields} WHERE id = ?', values)
    db.commit()
    return True


def delete_bookmark(db, bookmark_id):
    """Delete a bookmark.

    Args:
        db: Database connection.
        bookmark_id: Bookmark ID.

    Returns:
        bool: True if deleted.
    """
    db.execute('DELETE FROM bookmarks WHERE id = ?', (bookmark_id,))
    db.commit()
    return True


def list_bookmarks(db, archived=False, favorite=False, folder=None,
                   tag=None, sort='created_at', order='DESC',
                   page=1, per_page=25):
    """List bookmarks with filtering and pagination.

    Args:
        db: Database connection.
        archived: Include archived bookmarks.
        favorite: Filter favorites only.
        folder: Filter by folder name.
        tag: Filter by tag name.
        sort: Sort field name.
        order: Sort order (ASC/DESC).
        page: Page number (1-based).
        per_page: Items per page.

    Returns:
        tuple: (bookmarks list, total count)
    """
    conditions = []
    params = []

    if not archived:
        conditions.append('is_archived = 0')
    if favorite:
        conditions.append('is_favorite = 1')
    if folder:
        conditions.append('folder = ?')
        params.append(folder)

    if tag:
        conditions.append('''
            b.id IN (SELECT bt.bookmark_id FROM bookmark_tags bt
                     JOIN tags t ON bt.tag_id = t.id WHERE t.name = ?)
        ''')
        params.append(tag)

    where = 'WHERE ' + ' AND '.join(conditions) if conditions else ''

    # Validate sort field to prevent SQL injection
    allowed_sorts = {'created_at', 'title', 'reading_time', 'updated_at'}
    if sort not in allowed_sorts:
        sort = 'created_at'
    if order.upper() not in ('ASC', 'DESC'):
        order = 'DESC'

    # Get total count
    count_sql = f'SELECT COUNT(*) FROM bookmarks b {where}'
    total = db.execute(count_sql, params).fetchone()[0]

    # Get paginated results
    offset = (page - 1) * per_page
    sql = f'''
        SELECT b.* FROM bookmarks b
        {where}
        ORDER BY b.{sort} {order}
        LIMIT ? OFFSET ?
    '''
    params.extend([per_page, offset])
    bookmarks = db.execute(sql, params).fetchall()

    return bookmarks, total


def toggle_archive(db, bookmark_id):
    """Toggle archive status of a bookmark.

    Args:
        db: Database connection.
        bookmark_id: Bookmark ID.

    Returns:
        bool: New archive status.
    """
    bookmark = get_bookmark(db, bookmark_id)
    if not bookmark:
        return False
    new_status = 0 if bookmark['is_archived'] else 1
    db.execute('UPDATE bookmarks SET is_archived = ? WHERE id = ?', (new_status, bookmark_id))
    db.commit()
    return bool(new_status)


def toggle_favorite(db, bookmark_id):
    """Toggle favorite status of a bookmark.

    Args:
        db: Database connection.
        bookmark_id: Bookmark ID.

    Returns:
        bool: New favorite status.
    """
    bookmark = get_bookmark(db, bookmark_id)
    if not bookmark:
        return False
    new_status = 0 if bookmark['is_favorite'] else 1
    db.execute('UPDATE bookmarks SET is_favorite = ? WHERE id = ?', (new_status, bookmark_id))
    db.commit()
    return bool(new_status)


def get_stats(db):
    """Get bookmark statistics.

    Args:
        db: Database connection.

    Returns:
        dict: Statistics counts.
    """
    total = db.execute('SELECT COUNT(*) FROM bookmarks WHERE is_archived = 0').fetchone()[0]
    archived = db.execute('SELECT COUNT(*) FROM bookmarks WHERE is_archived = 1').fetchone()[0]
    favorites = db.execute('SELECT COUNT(*) FROM bookmarks WHERE is_favorite = 1').fetchone()[0]
    tags = db.execute('SELECT COUNT(*) FROM tags').fetchone()[0]
    folders = db.execute(
        'SELECT COUNT(DISTINCT folder) FROM bookmarks WHERE folder != ""'
    ).fetchone()[0]

    return {
        'total': total,
        'archived': archived,
        'favorites': favorites,
        'tags': tags,
        'folders': folders,
    }


# --- Tag Operations ---

def create_tag(db, name, color='#6366f1'):
    """Create a new tag.

    Args:
        db: Database connection.
        name: Tag name.
        color: Tag color hex code.

    Returns:
        int: Tag ID.
    """
    cursor = db.execute(
        'INSERT OR IGNORE INTO tags (name, color) VALUES (?, ?)',
        (name.lower().strip(), color)
    )
    db.commit()
    if cursor.lastrowid:
        return cursor.lastrowid
    # Tag already exists, return its ID
    tag = db.execute('SELECT id FROM tags WHERE name = ?', (name.lower().strip(),)).fetchone()
    return tag['id'] if tag else None


def get_tag(db, tag_id):
    """Get a tag by ID.

    Args:
        db: Database connection.
        tag_id: Tag ID.

    Returns:
        sqlite3.Row or None: Tag data.
    """
    return db.execute('SELECT * FROM tags WHERE id = ?', (tag_id,)).fetchone()


def get_tag_by_name(db, name):
    """Get a tag by name.

    Args:
        db: Database connection.
        name: Tag name.

    Returns:
        sqlite3.Row or None: Tag data.
    """
    return db.execute('SELECT * FROM tags WHERE name = ?', (name.lower().strip(),)).fetchone()


def list_tags(db):
    """List all tags with bookmark counts.

    Args:
        db: Database connection.

    Returns:
        list: Tags with counts.
    """
    return db.execute('''
        SELECT t.*, COUNT(bt.bookmark_id) as bookmark_count
        FROM tags t
        LEFT JOIN bookmark_tags bt ON t.id = bt.tag_id
        GROUP BY t.id
        ORDER BY t.name
    ''').fetchall()


def delete_tag(db, tag_id):
    """Delete a tag.

    Args:
        db: Database connection.
        tag_id: Tag ID.
    """
    db.execute('DELETE FROM tags WHERE id = ?', (tag_id,))
    db.commit()


def update_tag(db, tag_id, name=None, color=None):
    """Update a tag.

    Args:
        db: Database connection.
        tag_id: Tag ID.
        name: New tag name (optional).
        color: New tag color (optional).
    """
    if name:
        db.execute('UPDATE tags SET name = ? WHERE id = ?', (name.lower().strip(), tag_id))
    if color:
        db.execute('UPDATE tags SET color = ? WHERE id = ?', (color, tag_id))
    db.commit()


def add_tag_to_bookmark(db, bookmark_id, tag_name, color=None):
    """Add a tag to a bookmark.

    Args:
        db: Database connection.
        bookmark_id: Bookmark ID.
        tag_name: Tag name.
        color: Tag color (optional).

    Returns:
        int: Tag ID.
    """
    tag_id = create_tag(db, tag_name, color or '#6366f1')
    if tag_id:
        db.execute(
            'INSERT OR IGNORE INTO bookmark_tags (bookmark_id, tag_id) VALUES (?, ?)',
            (bookmark_id, tag_id)
        )
        db.commit()

        # Update FTS tags column
        _update_fts_tags(db, bookmark_id)
    return tag_id


def remove_tag_from_bookmark(db, bookmark_id, tag_id):
    """Remove a tag from a bookmark.

    Args:
        db: Database connection.
        bookmark_id: Bookmark ID.
        tag_id: Tag ID.
    """
    db.execute(
        'DELETE FROM bookmark_tags WHERE bookmark_id = ? AND tag_id = ?',
        (bookmark_id, tag_id)
    )
    db.commit()
    _update_fts_tags(db, bookmark_id)


def get_bookmark_tags(db, bookmark_id):
    """Get all tags for a bookmark.

    Args:
        db: Database connection.
        bookmark_id: Bookmark ID.

    Returns:
        list: Tag rows.
    """
    return db.execute('''
        SELECT t.* FROM tags t
        JOIN bookmark_tags bt ON t.id = bt.tag_id
        WHERE bt.bookmark_id = ?
        ORDER BY t.name
    ''', (bookmark_id,)).fetchall()


def _update_fts_tags(db, bookmark_id):
    """Update the tags column in FTS index for a bookmark.

    Args:
        db: Database connection.
        bookmark_id: Bookmark ID.
    """
    tags = get_bookmark_tags(db, bookmark_id)
    tag_names = ' '.join(t['name'] for t in tags)
    bookmark = get_bookmark(db, bookmark_id)
    if bookmark:
        # FTS5 doesn't support UPDATE, use delete+insert
        db.execute('''
            INSERT INTO bookmarks_fts(bookmarks_fts, rowid, title, content, tags)
            VALUES ('delete', ?, ?, ?, ?)
        ''', (bookmark_id, bookmark['title'], bookmark['content'], ''))
        db.execute('''
            INSERT INTO bookmarks_fts(rowid, title, content, tags)
            VALUES (?, ?, ?, ?)
        ''', (bookmark_id, bookmark['title'], bookmark['content'], tag_names))
        db.commit()


# --- Highlight Operations ---

def create_highlight(db, bookmark_id, text, color='#fbbf24',
                     note='', start_offset=0, end_offset=0):
    """Create a highlight annotation.

    Args:
        db: Database connection.
        bookmark_id: Bookmark ID.
        text: Highlighted text.
        color: Highlight color hex code.
        note: Optional note.
        start_offset: Start position in content.
        end_offset: End position in content.

    Returns:
        int: Highlight ID.
    """
    cursor = db.execute('''
        INSERT INTO highlights (bookmark_id, text, color, note, start_offset, end_offset)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (bookmark_id, text, color, note, start_offset, end_offset))
    db.commit()
    return cursor.lastrowid


def get_highlights(db, bookmark_id):
    """Get all highlights for a bookmark.

    Args:
        db: Database connection.
        bookmark_id: Bookmark ID.

    Returns:
        list: Highlight rows.
    """
    return db.execute('''
        SELECT * FROM highlights WHERE bookmark_id = ? ORDER BY start_offset
    ''', (bookmark_id,)).fetchall()


def delete_highlight(db, highlight_id):
    """Delete a highlight.

    Args:
        db: Database connection.
        highlight_id: Highlight ID.
    """
    db.execute('DELETE FROM highlights WHERE id = ?', (highlight_id,))
    db.commit()


def update_highlight_note(db, highlight_id, note):
    """Update a highlight's note.

    Args:
        db: Database connection.
        highlight_id: Highlight ID.
        note: New note text.
    """
    db.execute('UPDATE highlights SET note = ? WHERE id = ?', (note, highlight_id))
    db.commit()


# --- Settings Operations ---

def get_setting(db, key, default=''):
    """Get a setting value.

    Args:
        db: Database connection.
        key: Setting key.
        default: Default value if not found.

    Returns:
        str: Setting value.
    """
    row = db.execute('SELECT value FROM settings WHERE key = ?', (key,)).fetchone()
    return row['value'] if row else default


def set_setting(db, key, value):
    """Set a setting value.

    Args:
        db: Database connection.
        key: Setting key.
        value: Setting value.
    """
    db.execute(
        'INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)',
        (key, value)
    )
    db.commit()


# --- Folder Operations ---

def list_folders(db):
    """List all folders with bookmark counts.

    Args:
        db: Database connection.

    Returns:
        list: Folder names with counts.
    """
    return db.execute('''
        SELECT folder, COUNT(*) as bookmark_count
        FROM bookmarks
        WHERE folder != '' AND is_archived = 0
        GROUP BY folder
        ORDER BY folder
    ''').fetchall()


# --- Search Operations ---

def search_bookmarks(db, query, page=1, per_page=25):
    """Full-text search across bookmarks.

    Uses SQLite FTS5 to search titles, content, and tags.

    Args:
        db: Database connection.
        query: Search query string.
        page: Page number.
        per_page: Items per page.

    Returns:
        tuple: (results list, total count)
    """
    # Use FTS5 match syntax
    fts_query = query.strip()
    if not fts_query:
        return [], 0

    # Escape special FTS characters
    fts_query = fts_query.replace('"', '""')

    # Get total count
    count_sql = '''
        SELECT COUNT(*) FROM bookmarks_fts
        WHERE bookmarks_fts MATCH ?
    '''
    total = db.execute(count_sql, (fts_query,)).fetchone()[0]

    # Get results with ranking
    offset = (page - 1) * per_page
    sql = '''
        SELECT b.*, rank as search_rank
        FROM bookmarks b
        JOIN bookmarks_fts ON b.id = bookmarks_fts.rowid
        WHERE bookmarks_fts MATCH ?
        ORDER BY rank
        LIMIT ? OFFSET ?
    '''
    results = db.execute(sql, (fts_query, per_page, offset)).fetchall()

    return results, total


# --- RSS Operations ---

def get_recent_bookmarks(db, limit=20):
    """Get recent bookmarks for RSS feed.

    Args:
        db: Database connection.
        limit: Maximum number of bookmarks.

    Returns:
        list: Recent bookmark rows.
    """
    return db.execute('''
        SELECT * FROM bookmarks
        WHERE is_archived = 0
        ORDER BY created_at DESC
        LIMIT ?
    ''', (limit,)).fetchall()
