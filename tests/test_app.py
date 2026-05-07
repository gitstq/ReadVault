"""
ReadVault Unit Tests.

Tests core functionality including bookmark CRUD operations,
search, tags, highlights, and API endpoints.
"""

import json
import os
import sys
import tempfile
import unittest

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from readvault.app import create_app
from readvault.models import database as db_ops


class TestReadVaultApp(unittest.TestCase):
    """Test cases for the ReadVault application."""

    def setUp(self):
        """Set up test environment with a temporary database."""
        self.db_fd, self.db_path = tempfile.mkstemp(suffix='.db')
        self.app = create_app({
            'TESTING': True,
            'DATABASE': self.db_path,
            'SECRET_KEY': 'test-secret-key',
        })
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()

        # Initialize database schema
        db = self._get_db()
        from readvault.app import init_db_schema
        init_db_schema(db)

    def tearDown(self):
        """Clean up test environment."""
        self.ctx.pop()
        os.close(self.db_fd)
        os.unlink(self.db_path)

    def _get_db(self):
        """Get a database connection for testing."""
        import sqlite3
        db = sqlite3.connect(self.db_path)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return db

    # ===== Bookmark CRUD Tests =====

    def test_create_bookmark(self):
        """Test creating a new bookmark."""
        db = self._get_db()
        bookmark_id = db_ops.create_bookmark(
            db,
            url='https://example.com/article1',
            title='Test Article',
            content='This is the article content.',
            author='John Doe',
        )
        self.assertIsInstance(bookmark_id, int)
        self.assertGreater(bookmark_id, 0)

        bookmark = db_ops.get_bookmark(db, bookmark_id)
        self.assertIsNotNone(bookmark)
        self.assertEqual(bookmark['title'], 'Test Article')
        self.assertEqual(bookmark['author'], 'John Doe')
        self.assertEqual(bookmark['reading_time'], 1)
        db.close()

    def test_get_bookmark(self):
        """Test retrieving a bookmark by ID."""
        db = self._get_db()
        bookmark_id = db_ops.create_bookmark(
            db, url='https://example.com/test', title='Test'
        )

        bookmark = db_ops.get_bookmark(db, bookmark_id)
        self.assertIsNotNone(bookmark)
        self.assertEqual(bookmark['id'], bookmark_id)

        # Non-existent bookmark
        bookmark = db_ops.get_bookmark(db, 99999)
        self.assertIsNone(bookmark)
        db.close()

    def test_get_bookmark_by_url(self):
        """Test retrieving a bookmark by URL."""
        db = self._get_db()
        url = 'https://example.com/unique-url'
        db_ops.create_bookmark(db, url=url, title='Test')

        bookmark = db_ops.get_bookmark_by_url(db, url)
        self.assertIsNotNone(bookmark)
        self.assertEqual(bookmark['url'], url)

        bookmark = db_ops.get_bookmark_by_url(db, 'https://example.com/nonexistent')
        self.assertIsNone(bookmark)
        db.close()

    def test_update_bookmark(self):
        """Test updating bookmark fields."""
        db = self._get_db()
        bookmark_id = db_ops.create_bookmark(
            db, url='https://example.com/update', title='Original Title'
        )

        db_ops.update_bookmark(db, bookmark_id, title='Updated Title')
        bookmark = db_ops.get_bookmark(db, bookmark_id)
        self.assertEqual(bookmark['title'], 'Updated Title')

        # Update content should recalculate reading time
        long_content = ' '.join(['word'] * 1000)
        db_ops.update_bookmark(db, bookmark_id, content=long_content)
        bookmark = db_ops.get_bookmark(db, bookmark_id)
        self.assertEqual(bookmark['reading_time'], 5)
        db.close()

    def test_delete_bookmark(self):
        """Test deleting a bookmark."""
        db = self._get_db()
        bookmark_id = db_ops.create_bookmark(
            db, url='https://example.com/delete', title='Delete Me'
        )

        db_ops.delete_bookmark(db, bookmark_id)
        bookmark = db_ops.get_bookmark(db, bookmark_id)
        self.assertIsNone(bookmark)
        db.close()

    def test_toggle_archive(self):
        """Test toggling archive status."""
        db = self._get_db()
        bookmark_id = db_ops.create_bookmark(
            db, url='https://example.com/archive', title='Archive Test'
        )

        # Archive
        result = db_ops.toggle_archive(db, bookmark_id)
        self.assertTrue(result)
        bookmark = db_ops.get_bookmark(db, bookmark_id)
        self.assertEqual(bookmark['is_archived'], 1)

        # Unarchive
        result = db_ops.toggle_archive(db, bookmark_id)
        self.assertFalse(result)
        bookmark = db_ops.get_bookmark(db, bookmark_id)
        self.assertEqual(bookmark['is_archived'], 0)
        db.close()

    def test_toggle_favorite(self):
        """Test toggling favorite status."""
        db = self._get_db()
        bookmark_id = db_ops.create_bookmark(
            db, url='https://example.com/fav', title='Favorite Test'
        )

        result = db_ops.toggle_favorite(db, bookmark_id)
        self.assertTrue(result)

        result = db_ops.toggle_favorite(db, bookmark_id)
        self.assertFalse(result)
        db.close()

    def test_list_bookmarks(self):
        """Test listing bookmarks with pagination."""
        db = self._get_db()

        # Create test bookmarks
        for i in range(10):
            db_ops.create_bookmark(
                db,
                url=f'https://example.com/page-{i}',
                title=f'Page {i}',
            )

        # Test default listing
        bookmarks, total = db_ops.list_bookmarks(db, page=1, per_page=5)
        self.assertEqual(len(bookmarks), 5)
        self.assertEqual(total, 10)

        # Test page 2
        bookmarks, total = db_ops.list_bookmarks(db, page=2, per_page=5)
        self.assertEqual(len(bookmarks), 5)

        # Test favorites filter
        db_ops.toggle_favorite(db, 1)
        bookmarks, total = db_ops.list_bookmarks(db, favorite=True)
        self.assertEqual(len(bookmarks), 1)
        db.close()

    # ===== Tag Tests =====

    def test_create_tag(self):
        """Test creating a tag."""
        db = self._get_db()
        tag_id = db_ops.create_tag(db, 'python')
        self.assertIsInstance(tag_id, int)

        # Duplicate tag should return existing ID
        tag_id2 = db_ops.create_tag(db, 'python')
        self.assertEqual(tag_id, tag_id2)
        db.close()

    def test_list_tags(self):
        """Test listing tags with counts."""
        db = self._get_db()
        db_ops.create_tag(db, 'python')
        db_ops.create_tag(db, 'javascript')

        bookmark_id = db_ops.create_bookmark(
            db, url='https://example.com/tagged', title='Tagged'
        )
        db_ops.add_tag_to_bookmark(db, bookmark_id, 'python')

        tags = db_ops.list_tags(db)
        self.assertEqual(len(tags), 2)

        # Find python tag and check count
        python_tag = [t for t in tags if t['name'] == 'python'][0]
        self.assertEqual(python_tag['bookmark_count'], 1)
        db.close()

    def test_add_remove_tag_from_bookmark(self):
        """Test adding and removing tags from bookmarks."""
        db = self._get_db()
        bookmark_id = db_ops.create_bookmark(
            db, url='https://example.com/tags', title='Tags Test'
        )

        # Add tag
        tag_id = db_ops.add_tag_to_bookmark(db, bookmark_id, 'test-tag')
        tags = db_ops.get_bookmark_tags(db, bookmark_id)
        self.assertEqual(len(tags), 1)
        self.assertEqual(tags[0]['name'], 'test-tag')

        # Remove tag
        db_ops.remove_tag_from_bookmark(db, bookmark_id, tag_id)
        tags = db_ops.get_bookmark_tags(db, bookmark_id)
        self.assertEqual(len(tags), 0)
        db.close()

    def test_delete_tag(self):
        """Test deleting a tag."""
        db = self._get_db()
        tag_id = db_ops.create_tag(db, 'to-delete')
        db_ops.delete_tag(db, tag_id)
        tag = db_ops.get_tag(db, tag_id)
        self.assertIsNone(tag)
        db.close()

    # ===== Highlight Tests =====

    def test_create_highlight(self):
        """Test creating a highlight."""
        db = self._get_db()
        bookmark_id = db_ops.create_bookmark(
            db, url='https://example.com/highlight', title='Highlight Test',
            content='This is some content to highlight.',
        )

        highlight_id = db_ops.create_highlight(
            db, bookmark_id=bookmark_id,
            text='some content to highlight',
            color='#fbbf24',
            note='Important passage',
        )
        self.assertIsInstance(highlight_id, int)

        highlights = db_ops.get_highlights(db, bookmark_id)
        self.assertEqual(len(highlights), 1)
        self.assertEqual(highlights[0]['note'], 'Important passage')
        db.close()

    def test_delete_highlight(self):
        """Test deleting a highlight."""
        db = self._get_db()
        bookmark_id = db_ops.create_bookmark(
            db, url='https://example.com/del-hl', title='Test', content='Content'
        )
        highlight_id = db_ops.create_highlight(
            db, bookmark_id, text='Content', color='#fbbf24'
        )

        db_ops.delete_highlight(db, highlight_id)
        highlights = db_ops.get_highlights(db, bookmark_id)
        self.assertEqual(len(highlights), 0)
        db.close()

    # ===== Search Tests =====

    def test_search_bookmarks(self):
        """Test full-text search."""
        db = self._get_db()
        db_ops.create_bookmark(
            db, url='https://example.com/python-tutorial',
            title='Python Programming Tutorial',
            content='Learn Python programming with this comprehensive tutorial.',
        )
        db_ops.create_bookmark(
            db, url='https://example.com/javascript-guide',
            title='JavaScript Guide',
            content='A guide to JavaScript web development.',
        )

        # Search for 'python'
        results, total = db_ops.search_bookmarks(db, 'python')
        self.assertEqual(total, 1)
        self.assertIn('Python', results[0]['title'])

        # Search for 'programming'
        results, total = db_ops.search_bookmarks(db, 'programming')
        self.assertGreaterEqual(total, 1)

        # Empty search
        results, total = db_ops.search_bookmarks(db, '')
        self.assertEqual(total, 0)
        db.close()

    # ===== Settings Tests =====

    def test_get_set_setting(self):
        """Test getting and setting configuration values."""
        db = self._get_db()

        # Get default
        value = db_ops.get_setting(db, 'theme')
        self.assertEqual(value, 'light')

        # Set new value
        db_ops.set_setting(db, 'theme', 'dark')
        value = db_ops.get_setting(db, 'theme')
        self.assertEqual(value, 'dark')

        # Get non-existent setting
        value = db_ops.get_setting(db, 'nonexistent', 'default')
        self.assertEqual(value, 'default')
        db.close()

    # ===== Stats Tests =====

    def test_get_stats(self):
        """Test getting bookmark statistics."""
        db = self._get_db()
        db_ops.create_bookmark(db, url='https://example.com/1', title='B1')
        db_ops.create_bookmark(db, url='https://example.com/2', title='B2')
        db_ops.create_tag(db, 'tag1')

        stats = db_ops.get_stats(db)
        self.assertEqual(stats['total'], 2)
        self.assertEqual(stats['tags'], 1)
        db.close()

    # ===== Folder Tests =====

    def test_list_folders(self):
        """Test listing folders."""
        db = self._get_db()
        db_ops.create_bookmark(
            db, url='https://example.com/f1', title='F1', folder='Tech'
        )
        db_ops.create_bookmark(
            db, url='https://example.com/f2', title='F2', folder='Tech'
        )
        db_ops.create_bookmark(
            db, url='https://example.com/f3', title='F3', folder='Reading'
        )

        folders = db_ops.list_folders(db)
        self.assertEqual(len(folders), 2)
        db.close()

    # ===== API Endpoint Tests =====

    def test_api_list_bookmarks(self):
        """Test GET /api/bookmarks endpoint."""
        response = self.client.get('/api/bookmarks')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['success'])
        self.assertIn('data', data)
        self.assertIn('bookmarks', data['data'])

    def test_api_add_bookmark(self):
        """Test POST /api/bookmarks endpoint."""
        response = self.client.post('/api/bookmarks',
                                    json={'url': 'https://example.com/api-test',
                                          'title': 'API Test'},
                                    content_type='application/json')
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertTrue(data['success'])
        self.assertTrue(data['data']['is_new'])

    def test_api_add_bookmark_no_url(self):
        """Test POST /api/bookmarks without URL."""
        response = self.client.post('/api/bookmarks',
                                    json={'title': 'No URL'},
                                    content_type='application/json')
        self.assertEqual(response.status_code, 400)

    def test_api_get_bookmark(self):
        """Test GET /api/bookmarks/<id> endpoint."""
        # Create a bookmark first
        db = self._get_db()
        bookmark_id = db_ops.create_bookmark(
            db, url='https://example.com/get-test', title='Get Test'
        )
        db.close()

        response = self.client.get(f'/api/bookmarks/{bookmark_id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['data']['title'], 'Get Test')

    def test_api_delete_bookmark(self):
        """Test DELETE /api/bookmarks/<id> endpoint."""
        db = self._get_db()
        bookmark_id = db_ops.create_bookmark(
            db, url='https://example.com/del-test', title='Delete Test'
        )
        db.close()

        response = self.client.delete(f'/api/bookmarks/{bookmark_id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['data']['deleted'])

    def test_api_toggle_favorite(self):
        """Test POST /api/bookmarks/<id>/favorite endpoint."""
        db = self._get_db()
        bookmark_id = db_ops.create_bookmark(
            db, url='https://example.com/fav-test', title='Fav Test'
        )
        db.close()

        response = self.client.post(f'/api/bookmarks/{bookmark_id}/favorite')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['data']['is_favorite'])

    def test_api_toggle_archive(self):
        """Test POST /api/bookmarks/<id>/archive endpoint."""
        db = self._get_db()
        bookmark_id = db_ops.create_bookmark(
            db, url='https://example.com/arch-test', title='Arch Test'
        )
        db.close()

        response = self.client.post(f'/api/bookmarks/{bookmark_id}/archive')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['data']['is_archived'])

    def test_api_tags(self):
        """Test tag API endpoints."""
        # Create tag
        response = self.client.post('/api/tags',
                                    json={'name': 'test-api-tag'},
                                    content_type='application/json')
        self.assertEqual(response.status_code, 201)

        # List tags
        response = self.client.get('/api/tags')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertGreaterEqual(len(data['data']['tags']), 1)

    def test_api_search(self):
        """Test GET /api/search endpoint."""
        # Create searchable bookmark
        db = self._get_db()
        db_ops.create_bookmark(
            db, url='https://example.com/search-test',
            title='Searchable Python Article',
            content='This article is about Python programming.',
        )
        db.close()

        response = self.client.get('/api/search?q=python')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertGreaterEqual(data['data']['total'], 1)

    def test_api_settings(self):
        """Test settings API endpoints."""
        # Get settings
        response = self.client.get('/api/settings')
        self.assertEqual(response.status_code, 200)

        # Update settings
        response = self.client.put('/api/settings',
                                   json={'theme': 'dark'},
                                   content_type='application/json')
        self.assertEqual(response.status_code, 200)

    def test_api_stats(self):
        """Test GET /api/stats endpoint."""
        response = self.client.get('/api/stats')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('total', data['data'])

    def test_api_export(self):
        """Test GET /api/export endpoint."""
        response = self.client.get('/api/export?format=json')
        self.assertEqual(response.status_code, 200)

    def test_api_quick_add(self):
        """Test POST /api/quick-add endpoint."""
        response = self.client.post('/api/quick-add',
                                    json={'url': 'https://example.com/quick',
                                          'title': 'Quick Add Test'},
                                    content_type='application/json')
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertTrue(data['data']['is_new'])

    def test_api_highlights(self):
        """Test highlight API endpoints."""
        db = self._get_db()
        bookmark_id = db_ops.create_bookmark(
            db, url='https://example.com/hl-api', title='HL Test', content='Content'
        )
        db.close()

        # Create highlight
        response = self.client.post(f'/api/bookmarks/{bookmark_id}/highlights',
                                    json={'text': 'Content', 'color': '#fbbf24'},
                                    content_type='application/json')
        self.assertEqual(response.status_code, 201)

        # Get highlights
        response = self.client.get(f'/api/bookmarks/{bookmark_id}/highlights')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(len(data['data']['highlights']), 1)

    # ===== Page View Tests =====

    def test_index_page(self):
        """Test the index page loads."""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

    def test_add_page(self):
        """Test the add bookmark page loads."""
        response = self.client.get('/add')
        self.assertEqual(response.status_code, 200)

    def test_read_page(self):
        """Test the read page loads."""
        db = self._get_db()
        bookmark_id = db_ops.create_bookmark(
            db, url='https://example.com/read-test', title='Read Test',
            content='Article content here.'
        )
        db.close()

        response = self.client.get(f'/read/{bookmark_id}')
        self.assertEqual(response.status_code, 200)

    def test_tags_page(self):
        """Test the tags page loads."""
        response = self.client.get('/tags')
        self.assertEqual(response.status_code, 200)

    def test_search_page(self):
        """Test the search page loads."""
        response = self.client.get('/search')
        self.assertEqual(response.status_code, 200)

    def test_settings_page(self):
        """Test the settings page loads."""
        response = self.client.get('/settings')
        self.assertEqual(response.status_code, 200)

    def test_rss_feed(self):
        """Test the RSS feed generates."""
        response = self.client.get('/rss')
        self.assertEqual(response.status_code, 200)
        self.assertIn('application/xml', response.content_type)

    def test_404_page(self):
        """Test 404 handling."""
        response = self.client.get('/nonexistent-page')
        self.assertEqual(response.status_code, 404)


class TestExtractor(unittest.TestCase):
    """Test cases for the HTML content extractor."""

    def test_extract_title(self):
        """Test title extraction from HTML."""
        from readvault.utils.extractor import HTMLTextExtractor

        html = '<html><head><title>Test Page Title</title></head><body></body></html>'
        extractor = HTMLTextExtractor()
        extractor.feed(html)
        result = extractor.get_extracted_content()
        self.assertEqual(result['title'], 'Test Page Title')

    def test_extract_meta_description(self):
        """Test meta description extraction."""
        from readvault.utils.extractor import HTMLTextExtractor

        html = '''<html><head>
            <meta name="description" content="Test description">
            <title>Test</title>
        </head><body></body></html>'''
        extractor = HTMLTextExtractor()
        extractor.feed(html)
        result = extractor.get_extracted_content()
        self.assertEqual(result['description'], 'Test description')

    def test_extract_author(self):
        """Test author extraction from meta tag."""
        from readvault.utils.extractor import HTMLTextExtractor

        html = '''<html><head>
            <meta name="author" content="Jane Doe">
            <title>Test</title>
        </head><body></body></html>'''
        extractor = HTMLTextExtractor()
        extractor.feed(html)
        result = extractor.get_extracted_content()
        self.assertEqual(result['author'], 'Jane Doe')

    def test_extract_content_from_article(self):
        """Test content extraction from an article tag."""
        from readvault.utils.extractor import HTMLTextExtractor

        html = '''<html><head><title>Article Test</title></head>
        <body>
            <nav>Navigation links here</nav>
            <article>
                <h1>Main Article Title</h1>
                <p>This is the first paragraph of the article with enough text to be meaningful.</p>
                <p>This is the second paragraph with additional content for testing extraction.</p>
            </article>
            <footer>Footer content here</footer>
        </body></html>'''
        extractor = HTMLTextExtractor()
        extractor.feed(html)
        result = extractor.get_extracted_content()
        self.assertIn('first paragraph', result['content'])
        self.assertIn('second paragraph', result['content'])

    def test_skip_script_tags(self):
        """Test that script content is not extracted."""
        from readvault.utils.extractor import HTMLTextExtractor

        html = '''<html><head><title>Script Test</title></head>
        <body>
            <p>Real content here.</p>
            <script>var x = "this should not appear";</script>
        </body></html>'''
        extractor = HTMLTextExtractor()
        extractor.feed(html)
        result = extractor.get_extracted_content()
        self.assertIn('Real content', result['content'])
        self.assertNotIn('should not appear', result['content'])

    def test_skip_style_tags(self):
        """Test that style content is not extracted."""
        from readvault.utils.extractor import HTMLTextExtractor

        html = '''<html><head><title>Style Test</title></head>
        <body>
            <p>Real content here.</p>
            <style>.hidden { display: none; }</style>
        </body></html>'''
        extractor = HTMLTextExtractor()
        extractor.feed(html)
        result = extractor.get_extracted_content()
        self.assertIn('Real content', result['content'])
        self.assertNotIn('display: none', result['content'])

    def test_og_tags(self):
        """Test Open Graph tag extraction."""
        from readvault.utils.extractor import HTMLTextExtractor

        html = '''<html><head>
            <meta property="og:title" content="OG Title">
            <meta property="og:description" content="OG Description">
            <meta property="og:image" content="https://example.com/image.jpg">
            <title>Page Title</title>
        </head><body></body></html>'''
        extractor = HTMLTextExtractor()
        extractor.feed(html)
        result = extractor.get_extracted_content()
        self.assertEqual(result['title'], 'OG Title')
        self.assertEqual(result['og_image'], 'https://example.com/image.jpg')


class TestSearchUtils(unittest.TestCase):
    """Test cases for search utility functions."""

    def test_build_search_query(self):
        """Test FTS query building."""
        from readvault.utils.search import build_search_query

        self.assertEqual(build_search_query('python tutorial'), 'python tutorial')
        self.assertIsNone(build_search_query(None))

    def test_highlight_matches(self):
        """Test search result highlighting."""
        from readvault.utils.search import highlight_matches

        text = 'This is a sample text about Python programming and web development.'
        result = highlight_matches(text, 'python')
        self.assertIn('<mark>Python</mark>', result)

    def test_escape_fts_term(self):
        """Test FTS term escaping."""
        from readvault.utils.search import _escape_fts_term

        self.assertEqual(_escape_fts_term('test'), 'test')
        self.assertEqual(_escape_fts_term('test"quote'), 'testquote')
        self.assertEqual(_escape_fts_term('test*'), 'test')


if __name__ == '__main__':
    unittest.main()
