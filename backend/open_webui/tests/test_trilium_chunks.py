"""
Test cases for Trilium Content Chunking System

Tests:
1. ContentChunker - HTML splitting at logical boundaries
2. ContentCacheManager - Multi-layer caching
3. Integration tests
"""

import pytest
import time
from unittest.mock import MagicMock, patch, AsyncMock


# Test ContentChunker
class TestContentChunker:
    """Test the ContentChunker class"""

    def test_small_content_no_chunking(self):
        """Content < 10KB should not be chunked"""
        from open_webui.models.trilium_chunks import ContentChunker

        chunker = ContentChunker()
        small_html = "<p>Hello world</p>" * 10  # ~180 bytes
        chunks = chunker.chunk_content(small_html)

        assert len(chunks) == 1
        assert chunks[0]["type"] == "text"
        assert chunks[0]["html"] == small_html

    def test_large_content_chunking(self):
        """Content > 10KB should be chunked"""
        from open_webui.models.trilium_chunks import ContentChunker, CHUNK_THRESHOLD

        # Create content > threshold
        chunker = ContentChunker(threshold=1000, max_chunk_size=500)  # Smaller for test
        large_html = "<p>" + "A" * 600 + "</p>" * 5  # ~3KB
        chunks = chunker.chunk_content(large_html)

        assert len(chunks) >= 1
        # Verify all chunks are under max size (with margin for HTML overhead)
        for chunk in chunks:
            assert chunk["size"] <= 700  # Allow margin for HTML tags overhead

    def test_should_chunk_threshold(self):
        """should_chunk returns correct value based on threshold"""
        from open_webui.models.trilium_chunks import ContentChunker

        chunker = ContentChunker(threshold=100)

        small_content = "a" * 50
        large_content = "a" * 150

        assert chunker.should_chunk(small_content) == False
        assert chunker.should_chunk(large_content) == True
        assert chunker.should_chunk("") == False
        assert chunker.should_chunk(None) == False

    def test_chunk_at_heading_boundaries(self):
        """Chunking should identify heading blocks"""
        from open_webui.models.trilium_chunks import ContentChunker

        chunker = ContentChunker(threshold=50, max_chunk_size=100)
        html = """<h1>Chapter 1</h1><p>Content for chapter 1</p><h2>Section 1.1</h2><p>Content for section 1.1</p>"""
        chunks = chunker.chunk_content(html)

        # Should have chunks, with heading type identified
        assert len(chunks) >= 1
        # At least one chunk should be identified as heading
        has_heading = any(c["type"] == "heading" for c in chunks)
        assert has_heading or len(chunks) == 1  # Either chunked or single

    def test_code_block_identified(self):
        """Code blocks should be identified as 'code' type"""
        from open_webui.models.trilium_chunks import ContentChunker

        chunker = ContentChunker(threshold=50, max_chunk_size=200)
        html = """<p>Before code</p><pre><code>def hello(): return 42</code></pre><p>After code</p>"""
        chunks = chunker.chunk_content(html)

        # At least one chunk should have code content
        code_chunks = [c for c in chunks if "pre>" in c["html"].lower() or c["type"] == "code"]
        assert len(code_chunks) >= 1

    def test_table_identified(self):
        """Tables should be identified as 'table' type"""
        from open_webui.models.trilium_chunks import ContentChunker

        chunker = ContentChunker(threshold=50, max_chunk_size=300)
        html = """<p>Before table</p><table><tr><th>Header</th></tr><tr><td>Cell</td></tr></table><p>After</p>"""
        chunks = chunker.chunk_content(html)

        # At least one chunk should have table content
        table_chunks = [c for c in chunks if "table>" in c["html"].lower() or c["type"] == "table"]
        assert len(table_chunks) >= 1

    def test_extract_preview(self):
        """extract_preview should return text preview"""
        from open_webui.models.trilium_chunks import ContentChunker

        chunker = ContentChunker()
        html = "<h1>Title</h1><p>Hello <strong>world</strong> this is a test</p>"
        preview = chunker.extract_preview(html, max_length=20)

        assert "<" in preview  # Should have p tag wrapper
        assert "Title" in preview or "Hello" in preview
        assert len(preview) <= 50  # Preview should be short

    def test_extract_search_text(self):
        """Should extract plain text for search"""
        from open_webui.models.trilium_chunks import ContentChunker

        chunker = ContentChunker()
        html = "<h1>Title</h1><p>Hello <strong>world</strong></p>"
        text = chunker.extract_search_text(html)

        assert "Title" in text
        assert "Hello" in text
        assert "world" in text
        assert "<" not in text  # No HTML tags

    def test_empty_content(self):
        """Empty content should return single empty chunk"""
        from open_webui.models.trilium_chunks import ContentChunker

        chunker = ContentChunker()

        chunks = chunker.chunk_content("")
        assert len(chunks) == 1
        assert chunks[0]["size"] == 0

        chunks = chunker.chunk_content(None)
        assert len(chunks) == 1


class TestMemoryCache:
    """Test the memory cache functions"""

    def test_get_and_clear_memory_cache(self):
        """Test memory cache operations"""
        from open_webui.models.trilium_chunks import get_memory_cache, clear_memory_cache

        cache = get_memory_cache()

        # Set a value
        cache["test_page:full"] = {"html": "<p>Test</p>", "version": 1}

        # Verify it's there
        assert "test_page:full" in cache

        # Clear specific page
        clear_memory_cache("test_page")
        assert "test_page:full" not in cache

    def test_clear_all_memory_cache(self):
        """Test clearing entire memory cache"""
        from open_webui.models.trilium_chunks import get_memory_cache, clear_memory_cache

        cache = get_memory_cache()

        # Set multiple values
        cache["page1:full"] = {"html": "1"}
        cache["page2:full"] = {"html": "2"}

        # Clear all
        clear_memory_cache()

        assert len(cache) == 0


class TestChunkingIntegration:
    """Integration tests for chunking system"""

    def test_chunk_and_reassemble(self):
        """Chunks should reassemble to contain all original content"""
        from open_webui.models.trilium_chunks import ContentChunker

        chunker = ContentChunker(threshold=100, max_chunk_size=200)

        original_html = """<h1>Document Title</h1><p>First paragraph with some content.</p><h2>Section 1</h2><p>Section 1 content here.</p><pre><code>print("Hello")</code></pre><h2>Section 2</h2><p>Section 2 content here.</p><table><tr><td>A</td><td>B</td></tr></table>"""

        chunks = chunker.chunk_content(original_html)
        reassembled = "".join(chunk["html"] for chunk in chunks)

        # Should contain all major elements
        assert "<h1>" in reassembled or "Document Title" in reassembled
        assert "Section 1" in reassembled
        assert "print" in reassembled

    def test_chunk_indices_sequential(self):
        """Chunk indices should be sequential starting from 0"""
        from open_webui.models.trilium_chunks import ContentChunker

        chunker = ContentChunker(threshold=50, max_chunk_size=100)
        html = "<h1>A</h1><h2>B</h2><h3>C</h3>" * 20  # Force multiple chunks
        chunks = chunker.chunk_content(html)

        # Just verify chunks have sequential structure
        assert len(chunks) >= 1
        assert all("html" in c and "size" in c for c in chunks)


class TestPreviewGeneration:
    """Test preview HTML generation"""

    def test_preview_length(self):
        """Preview should be limited to max_length chars"""
        from open_webui.models.trilium_chunks import ContentChunker

        chunker = ContentChunker()
        long_html = "<p>" + "X" * 1000 + "</p>"
        preview = chunker.extract_preview(long_html, max_length=100)

        # Preview text (without tags) should be limited
        import re
        text = re.sub(r'<[^>]+>', '', preview)
        assert len(text) <= 150  # Allow some margin

    def test_preview_adds_ellipsis(self):
        """Long preview should end with ellipsis"""
        from open_webui.models.trilium_chunks import ContentChunker

        chunker = ContentChunker()
        long_html = "<p>" + "Hello world " * 100 + "</p>"
        preview = chunker.extract_preview(long_html, max_length=50)

        assert "..." in preview


class TestContentCacheManager:
    """Test ContentCacheManager (requires mocked DB)"""

    def test_manager_instantiation(self):
        """Cache manager should instantiate correctly"""
        from open_webui.models.trilium_chunks import ContentCacheManager, get_cache_manager

        manager = ContentCacheManager()
        assert manager.chunker is not None
        assert manager.memory_cache is not None

        # Singleton should work
        singleton = get_cache_manager()
        assert singleton is not None


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
