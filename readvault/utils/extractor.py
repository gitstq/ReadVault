"""
Web Page Content Extractor.

Extracts main content from web pages using only Python standard library.
Uses urllib for HTTP requests and html.parser for HTML parsing.

Implements a readability-inspired algorithm to identify the main content
area of a web page by analyzing DOM structure and text density.
"""

import urllib.request
import urllib.parse
import urllib.error
import html.parser
import re
import ssl
from html import unescape


# User agent string for HTTP requests
USER_AGENT = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
    'AppleWebKit/537.36 (KHTML, like Gecko) '
    'Chrome/120.0.0.0 Safari/537.36'
)

# Default timeout for HTTP requests (seconds)
DEFAULT_TIMEOUT = 15

# Create SSL context that doesn't verify certificates
# (useful for self-signed certs in self-hosted environments)
_ssl_context = ssl.create_default_context()
_ssl_context.check_hostname = False
_ssl_context.verify_mode = ssl.CERT_NONE


class HTMLTextExtractor(html.parser.HTMLParser):
    """Extract text content and metadata from HTML.

    Parses HTML and extracts the title, meta description, author,
    publication date, and main text content using a scoring algorithm
    to identify the most likely content container.
    """

    # Tags that indicate navigation, ads, or non-content elements
    SKIP_TAGS = frozenset([
        'script', 'style', 'noscript', 'iframe', 'svg',
        'nav', 'header', 'footer', 'aside',
        'button', 'input', 'select', 'textarea', 'form',
    ])

    # Tags that are likely content containers
    CONTENT_TAGS = frozenset([
        'article', 'main', 'section', 'div', 'p', 'td',
    ])

    # Tags whose text content should be weighted more heavily
    POSITIVE_TAGS = frozenset([
        'article', 'main', 'section',
        'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
        'p', 'pre', 'blockquote',
    ])

    # Tags that reduce content score
    NEGATIVE_TAGS = frozenset([
        'aside', 'nav', 'footer', 'header',
        'ul', 'ol', 'li', 'table',
    ])

    def __init__(self):
        """Initialize the parser with empty data structures."""
        super().__init__()
        self.title = ''
        self.meta_description = ''
        self.meta_author = ''
        self.meta_date = ''
        self.og_title = ''
        self.og_description = ''
        self.og_image = ''

        # Content extraction state
        self._in_title = False
        self._in_head = False
        self._in_skip = 0  # Depth counter for skip tags
        self._in_body = False
        self._current_tag = ''
        self._tag_stack = []  # Stack of open tags
        self._text_buffer = []  # Current text being collected
        self._blocks = []  # Collected text blocks with scores
        self._current_attrs = {}
        self._link_density = 0.0
        self._text_length = 0
        self._link_text_length = 0
        self._in_link = False

    def handle_starttag(self, tag, attrs):
        """Handle opening HTML tags.

        Args:
            tag: Lowercase tag name.
            attrs: List of (name, value) attribute pairs.
        """
        tag = tag.lower()
        attrs_dict = dict(attrs)
        self._current_tag = tag
        self._current_attrs = attrs_dict
        self._tag_stack.append(tag)

        # Track title
        if tag == 'title':
            self._in_title = True

        # Track head section
        if tag == 'head':
            self._in_head = True

        # Track body
        if tag == 'body':
            self._in_body = True

        # Track links for link density calculation
        if tag == 'a':
            self._in_link = True

        # Skip non-content tags
        if tag in self.SKIP_TAGS:
            self._in_skip += 1

        # Handle meta tags
        if tag == 'meta':
            name = attrs_dict.get('name', '').lower()
            content = attrs_dict.get('content', '')
            prop = attrs_dict.get('property', '').lower()

            if name == 'description':
                self.meta_description = content
            elif name == 'author':
                self.meta_author = content
            elif name == 'date' or name == 'article:published_time':
                self.meta_date = content
            elif prop == 'og:title':
                self.og_title = content
            elif prop == 'og:description':
                self.og_description = content
            elif prop == 'og:image':
                self.og_image = content

        # Handle link tags (favicon)
        if tag == 'link':
            rel = attrs_dict.get('rel', '').lower()
            href = attrs_dict.get('href', '')
            if 'icon' in rel and href:
                self.favicon_url = href

        # Flush text buffer at block-level tags
        if tag in ('p', 'div', 'br', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
                    'li', 'tr', 'blockquote', 'pre', 'section', 'article'):
            self._flush_buffer()

    def handle_endtag(self, tag):
        """Handle closing HTML tags.

        Args:
            tag: Lowercase tag name.
        """
        tag = tag.lower()

        if self._tag_stack and self._tag_stack[-1] == tag:
            self._tag_stack.pop()

        if tag == 'title':
            self._in_title = False
        if tag == 'head':
            self._in_head = False
        if tag == 'body':
            self._in_body = False
        if tag == 'a':
            self._in_link = False

        if tag in self.SKIP_TAGS and self._in_skip > 0:
            self._in_skip -= 1

        # Flush at end of block tags
        if tag in ('p', 'div', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
                    'li', 'tr', 'blockquote', 'pre', 'section', 'article'):
            self._flush_buffer()

    def handle_data(self, data):
        """Handle text data within HTML elements.

        Args:
            data: Text content string.
        """
        # Collect title text
        if self._in_title:
            self.title += data

        # Skip content inside non-content tags
        if self._in_skip > 0:
            return

        # Skip content in head section (except title)
        if self._in_head:
            return

        # Track text and link text for density calculation
        stripped = data.strip()
        if stripped:
            self._text_length += len(stripped)
            if self._in_link:
                self._link_text_length += len(stripped)

        # Add to buffer
        self._text_buffer.append(data)

    def handle_entityref(self, name):
        """Handle HTML entity references (e.g., &amp;).

        Args:
            name: Entity name (without & and ;).
        """
        self._text_buffer.append(unescape(f'&{name};'))

    def handle_charref(self, name):
        """Handle numeric character references (e.g., &#123;).

        Args:
            name: Character reference string.
        """
        self._text_buffer.append(unescape(f'&#{name};'))

    def _flush_buffer(self):
        """Flush the text buffer into a scored block."""
        if self._in_skip > 0:
            self._text_buffer = []
            return

        text = ''.join(self._text_buffer)
        text = ' '.join(text.split())  # Normalize whitespace

        if not text or len(text) < 10:
            self._text_buffer = []
            return

        # Calculate block score
        score = 0

        # Base score from text length
        score += len(text)

        # Bonus for positive content tags
        for tag in self._tag_stack:
            if tag in self.POSITIVE_TAGS:
                score += 50
            if tag in self.NEGATIVE_TAGS:
                score -= 20

        # Penalty for high link density
        if self._text_length > 0:
            link_density = self._link_text_length / self._text_length
            if link_density > 0.5:
                score *= 0.3
            elif link_density > 0.3:
                score *= 0.6

        # Bonus for paragraphs (strong content signal)
        if self._current_tag == 'p':
            score += 30

        self._blocks.append({
            'text': text,
            'score': score,
            'tag': self._current_tag,
        })

        # Reset counters
        self._text_buffer = []
        self._text_length = 0
        self._link_text_length = 0

    def get_extracted_content(self):
        """Get the extracted main content.

        Uses scoring to select the best content blocks and
        assembles them into a coherent article.

        Returns:
            dict: Extracted content with keys:
                - title: Page title
                - content: Main text content
                - author: Author name
                - published_date: Publication date
                - excerpt: Short excerpt
                - description: Meta description
                - og_image: Open Graph image URL
                - favicon_url: Favicon URL
        """
        # Flush any remaining buffer
        self._flush_buffer()

        # Determine the best title
        title = self.og_title or self.title or ''

        # If no blocks found, return minimal info
        if not self._blocks:
            return {
                'title': title,
                'content': self.meta_description or '',
                'author': self.meta_author,
                'published_date': self._normalize_date(self.meta_date),
                'excerpt': self.meta_description or self.og_description,
                'description': self.meta_description or self.og_description,
                'og_image': self.og_image,
                'favicon_url': getattr(self, 'favicon_url', ''),
            }

        # Score-based content selection
        # Sort blocks by score
        sorted_blocks = sorted(self._blocks, key=lambda b: b['score'], reverse=True)

        # Use the top blocks that collectively contain the main content
        # Start with the highest-scoring block and include nearby blocks
        threshold = sorted_blocks[0]['score'] * 0.3
        selected = [b for b in sorted_blocks if b['score'] >= threshold]

        # Sort selected blocks by their original order (approximate)
        # We maintain original order by using the index
        selected_with_idx = []
        for block in selected:
            idx = self._blocks.index(block)
            selected_with_idx.append((idx, block))
        selected_with_idx.sort(key=lambda x: x[0])

        # Assemble content
        paragraphs = []
        for _, block in selected_with_idx:
            text = block['text'].strip()
            if len(text) > 5:  # Skip very short fragments
                paragraphs.append(text)

        content = '\n\n'.join(paragraphs)

        # Create excerpt from first meaningful paragraph
        excerpt = self.meta_description or self.og_description
        if not excerpt and paragraphs:
            excerpt = paragraphs[0][:300]
            if len(paragraphs[0]) > 300:
                excerpt += '...'

        return {
            'title': title.strip(),
            'content': content.strip(),
            'author': self.meta_author.strip() if self.meta_author else '',
            'published_date': self._normalize_date(self.meta_date),
            'excerpt': excerpt.strip() if excerpt else '',
            'description': (self.meta_description or self.og_description).strip(),
            'og_image': self.og_image,
            'favicon_url': getattr(self, 'favicon_url', ''),
        }

    @staticmethod
    def _normalize_date(date_str):
        """Normalize various date formats to ISO 8601.

        Args:
            date_str: Date string in various formats.

        Returns:
            str: ISO 8601 formatted date string, or empty string.
        """
        if not date_str:
            return ''

        # Common date format patterns
        patterns = [
            (r'(\d{4})-(\d{2})-(\d{2})', '{0}-{1}-{2}'),
            (r'(\d{4})/(\d{2})/(\d{2})', '{0}-{1}-{2}'),
            (r'(\d{2})/(\d{2})/(\d{4})', '{2}-{0}-{1}'),
        ]

        for pattern, fmt in patterns:
            match = re.search(pattern, date_str)
            if match:
                return fmt.format(*match.groups())

        # Return as-is if no pattern matches
        return date_str


def fetch_url(url, timeout=DEFAULT_TIMEOUT):
    """Fetch content from a URL.

    Args:
        url: URL to fetch.
        timeout: Request timeout in seconds.

    Returns:
        tuple: (html_content, final_url, error_message)
    """
    # Ensure URL has a scheme
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url

    # Parse URL to handle redirects manually
    parsed = urllib.parse.urlparse(url)

    try:
        request = urllib.request.Request(
            url,
            headers={
                'User-Agent': USER_AGENT,
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'identity',
            }
        )

        response = urllib.request.urlopen(request, timeout=timeout, context=_ssl_context)
        final_url = response.url
        content_type = response.headers.get('Content-Type', '')

        # Only process HTML content
        if 'text/html' not in content_type and 'application/xhtml' not in content_type:
            return '', final_url, 'Not HTML content'

        # Read content with chunked decoding
        raw_data = response.read()

        # Detect encoding
        encoding = 'utf-8'
        if 'charset=' in content_type:
            encoding = content_type.split('charset=')[-1].strip().rstrip(';')

        # Try to decode
        try:
            html_content = raw_data.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            # Fallback to common encodings
            for enc in ['utf-8', 'iso-8859-1', 'windows-1252', 'gbk', 'gb2312']:
                try:
                    html_content = raw_data.decode(enc)
                    break
                except (UnicodeDecodeError, LookupError):
                    continue
            else:
                html_content = raw_data.decode('utf-8', errors='replace')

        return html_content, final_url, None

    except urllib.error.HTTPError as e:
        return '', url, f'HTTP Error {e.code}: {e.reason}'
    except urllib.error.URLError as e:
        return '', url, f'URL Error: {e.reason}'
    except TimeoutError:
        return '', url, 'Request timed out'
    except Exception as e:
        return '', url, f'Error: {str(e)}'


def extract_content(url, timeout=DEFAULT_TIMEOUT):
    """Extract main content from a web page.

    Fetches the URL and extracts the title, main content, author,
    and other metadata using the readability-inspired algorithm.

    Args:
        url: URL of the web page to extract.
        timeout: Request timeout in seconds.

    Returns:
        dict: Extracted content with keys:
            - url: Final URL (after redirects)
            - title: Page title
            - content: Main text content (HTML cleaned)
            - author: Author name
            - published_date: Publication date
            - excerpt: Short excerpt
            - description: Meta description
            - og_image: Open Graph image URL
            - favicon_url: Favicon URL
            - error: Error message (if any)
    """
    html_content, final_url, error = fetch_url(url, timeout)

    if error:
        return {
            'url': url,
            'title': '',
            'content': '',
            'author': '',
            'published_date': '',
            'excerpt': '',
            'description': '',
            'og_image': '',
            'favicon_url': '',
            'error': error,
        }

    # Parse and extract content
    extractor = HTMLTextExtractor()
    try:
        extractor.feed(html_content)
    except Exception:
        # If parsing fails, return raw text
        pass

    result = extractor.get_extracted_content()
    result['url'] = final_url
    result['error'] = None

    # Convert relative URLs to absolute for images
    if result.get('og_image') and not result['og_image'].startswith(('http://', 'https://')):
        result['og_image'] = urllib.parse.urljoin(final_url, result['og_image'])
    if result.get('favicon_url') and not result['favicon_url'].startswith(('http://', 'https://')):
        result['favicon_url'] = urllib.parse.urljoin(final_url, result['favicon_url'])

    return result


def extract_title_only(url, timeout=DEFAULT_TIMEOUT):
    """Extract only the title from a web page (faster).

    Args:
        url: URL of the web page.
        timeout: Request timeout in seconds.

    Returns:
        str: Page title, or empty string on error.
    """
    html_content, _, error = fetch_url(url, timeout)
    if error:
        return ''

    # Simple regex-based title extraction (faster than full parse)
    match = re.search(r'<title[^>]*>(.*?)</title>', html_content, re.DOTALL | re.IGNORECASE)
    if match:
        title = unescape(match.group(1)).strip()
        return ' '.join(title.split())  # Normalize whitespace
    return ''
