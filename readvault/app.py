"""
ReadVault Flask Application Factory.

Creates and configures the Flask app with all extensions,
blueprints, and database initialization.
"""

import os
import sqlite3

from flask import Flask, g, render_template, current_app


def get_db():
    """Get database connection for current request.

    Returns the existing connection if one exists in the
    request context, otherwise creates a new one.

    Returns:
        sqlite3.Connection: Database connection with row factory enabled.
    """
    if 'db' not in g:
        db_path = g.get('_db_path') or current_app.config.get('DATABASE',
            os.path.join(os.path.dirname(os.path.dirname(__file__)), 'readvault.db'))
        g.db = sqlite3.connect(db_path)
        g.db.row_factory = sqlite3.Row
        # Enable foreign keys
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    """Close database connection at end of request.

    Args:
        e: Optional exception object (unused, required by Flask teardown).
    """
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_app(app):
    """Initialize the Flask application.

    Registers teardown handler and initializes the database schema.

    Args:
        app: Flask application instance.
    """
    app.teardown_appcontext(close_db)

    @app.before_request
    def ensure_db():
        """Ensure database connection is available for every request."""
        get_db()

    # Initialize database tables
    with app.app_context():
        db_path = app.config.get('DATABASE',
            os.path.join(os.path.dirname(os.path.dirname(__file__)), 'readvault.db'))
        # Ensure directory exists
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        db = sqlite3.connect(db_path)
        db.row_factory = sqlite3.Row
        init_db_schema(db)
        db.close()


def init_db_schema(db):
    """Create all database tables and indexes if they don't exist.

    Args:
        db: sqlite3.Connection instance.
    """
    db.executescript('''
        CREATE TABLE IF NOT EXISTS bookmarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL,
            title TEXT NOT NULL DEFAULT '',
            content TEXT NOT NULL DEFAULT '',
            author TEXT DEFAULT '',
            published_date TEXT DEFAULT '',
            excerpt TEXT DEFAULT '',
            favicon_url TEXT DEFAULT '',
            thumbnail_url TEXT DEFAULT '',
            reading_time INTEGER DEFAULT 0,
            is_archived INTEGER DEFAULT 0,
            is_favorite INTEGER DEFAULT 0,
            folder TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            color TEXT DEFAULT '#6366f1',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS bookmark_tags (
            bookmark_id INTEGER NOT NULL,
            tag_id INTEGER NOT NULL,
            PRIMARY KEY (bookmark_id, tag_id),
            FOREIGN KEY (bookmark_id) REFERENCES bookmarks(id) ON DELETE CASCADE,
            FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS highlights (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bookmark_id INTEGER NOT NULL,
            text TEXT NOT NULL,
            note TEXT DEFAULT '',
            color TEXT DEFAULT '#fbbf24',
            start_offset INTEGER NOT NULL,
            end_offset INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (bookmark_id) REFERENCES bookmarks(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL DEFAULT ''
        );

        -- FTS5 virtual table for full-text search
        CREATE VIRTUAL TABLE IF NOT EXISTS bookmarks_fts USING fts5(
            title,
            content,
            tags,
            content='bookmarks',
            content_rowid='id',
            tokenize='porter unicode61'
        );

        -- Triggers to keep FTS index in sync
        CREATE TRIGGER IF NOT EXISTS bookmarks_ai AFTER INSERT ON bookmarks BEGIN
            INSERT INTO bookmarks_fts(rowid, title, content, tags)
            VALUES (new.id, new.title, new.content, '');
        END;

        CREATE TRIGGER IF NOT EXISTS bookmarks_ad AFTER DELETE ON bookmarks BEGIN
            INSERT INTO bookmarks_fts(bookmarks_fts, rowid, title, content, tags)
            VALUES ('delete', old.id, old.title, old.content, '');
        END;

        CREATE TRIGGER IF NOT EXISTS bookmarks_au AFTER UPDATE ON bookmarks BEGIN
            INSERT INTO bookmarks_fts(bookmarks_fts, rowid, title, content, tags)
            VALUES ('delete', old.id, old.title, old.content, '');
            INSERT INTO bookmarks_fts(rowid, title, content, tags)
            VALUES (new.id, new.title, new.content, '');
        END;

        -- Indexes for common queries
        CREATE INDEX IF NOT EXISTS idx_bookmarks_url ON bookmarks(url);
        CREATE INDEX IF NOT EXISTS idx_bookmarks_archived ON bookmarks(is_archived);
        CREATE INDEX IF NOT EXISTS idx_bookmarks_favorite ON bookmarks(is_favorite);
        CREATE INDEX IF NOT EXISTS idx_bookmarks_folder ON bookmarks(folder);
        CREATE INDEX IF NOT EXISTS idx_bookmarks_created ON bookmarks(created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_bookmark_tags_bookmark ON bookmark_tags(bookmark_id);
        CREATE INDEX IF NOT EXISTS idx_bookmark_tags_tag ON bookmark_tags(tag_id);
        CREATE INDEX IF NOT EXISTS idx_highlights_bookmark ON highlights(bookmark_id);

        -- Insert default settings if not present
        INSERT OR IGNORE INTO settings (key, value) VALUES ('theme', 'light');
        INSERT OR IGNORE INTO settings (key, value) VALUES ('items_per_page', '25');
        INSERT OR IGNORE INTO settings (key, value) VALUES ('auto_archive_days', '0');
        INSERT OR IGNORE INTO settings (key, value) VALUES ('site_title', 'ReadVault');
    ''')
    db.commit()


def create_app(test_config=None):
    """Application factory for creating Flask app instances.

    Creates and configures a new Flask application with all
    blueprints registered and database initialized.

    Args:
        test_config: Optional dict of test configuration overrides.

    Returns:
        Flask: Configured Flask application instance.
    """
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'templates'),
        static_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static')
    )

    # Default configuration
    app.config.from_mapping(
        SECRET_KEY=os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production'),
        DATABASE=os.path.join(app.instance_path, 'readvault.db'),
        PER_PAGE=int(os.environ.get('PER_PAGE', '25')),
        SITE_TITLE=os.environ.get('SITE_TITLE', 'ReadVault'),
    )

    # Override config with test config if provided
    if test_config is not None:
        app.config.from_mapping(test_config)

    # Ensure instance folder exists
    os.makedirs(app.instance_path, exist_ok=True)

    # Initialize database
    init_app(app)

    # Register blueprints
    from .routes import api, views
    app.register_blueprint(api.bp)
    app.register_blueprint(views.bp)

    # Custom template filters
    @app.template_filter('timeago')
    def timeago_filter(dt_str):
        """Convert ISO timestamp to human-readable relative time.

        Args:
            dt_str: ISO format datetime string.

        Returns:
            str: Human-readable relative time string.
        """
        from datetime import datetime, timezone
        try:
            if dt_str:
                dt = datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
                now = datetime.now(timezone.utc)
                diff = now - dt
                seconds = int(diff.total_seconds())
                if seconds < 60:
                    return 'just now'
                elif seconds < 3600:
                    return f'{seconds // 60}m ago'
                elif seconds < 86400:
                    return f'{seconds // 3600}h ago'
                elif seconds < 2592000:
                    return f'{seconds // 86400}d ago'
                else:
                    return dt.strftime('%Y-%m-%d')
            return ''
        except (ValueError, TypeError):
            return ''

    @app.template_filter('truncate_html')
    def truncate_html_filter(text, length=200):
        """Truncate text to specified length, removing HTML tags.

        Args:
            text: Input text that may contain HTML.
            length: Maximum character length.

        Returns:
            str: Plain text truncated to length.
        """
        import re
        clean = re.sub(r'<[^>]+>', '', text or '')
        clean = ' '.join(clean.split())
        if len(clean) > length:
            return clean[:length] + '...'
        return clean

    @app.template_filter('reading_time')
    def reading_time_filter(word_count):
        """Convert word count to estimated reading time.

        Args:
            word_count: Number of words in the content.

        Returns:
            str: Formatted reading time string.
        """
        minutes = max(1, (word_count or 0) // 200)
        if minutes < 1:
            return '< 1 min'
        return f'{minutes} min'

    # Error handlers
    @app.errorhandler(404)
    def page_not_found(e):
        """Handle 404 Not Found errors."""
        return render_template('base.html', content='Page not found'), 404

    @app.errorhandler(500)
    def internal_error(e):
        """Handle 500 Internal Server errors."""
        return render_template('base.html', content='Internal server error'), 500

    return app
