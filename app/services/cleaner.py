import re
import unicodedata
from typing import Optional
from bs4 import BeautifulSoup
import chardet


class DocumentCleaner:
    """Cleans messy SharePoint/OneNote exported markdown"""
    
    def __init__(self):
        self.encoding_fixes = [
            ('â€™', "'"),
            ('â€œ', '"'),
            ('â€', '"'),
            ('â€"', '—'),
            ('â€"', '–'),
            ('Â', ''),
        ]
    
    def clean(self, text: str, source_path: Optional[str] = None) -> str:
        """
        Master cleaning pipeline for SharePoint/OneNote exports
        
        Args:
            text: Raw markdown text
            source_path: Optional file path for logging
            
        Returns:
            Cleaned markdown text
        """
        # 1. Fix encoding issues
        text = self._fix_encoding(text)
        
        # 2. Normalize unicode
        text = unicodedata.normalize('NFKC', text)
        
        # 3. Remove HTML artifacts
        text = self._remove_html_artifacts(text)
        
        # 4. Fix broken markdown formatting
        text = self._fix_markdown_formatting(text)
        
        # 5. Clean up whitespace
        text = self._clean_whitespace(text)
        
        # 6. Fix broken links
        text = self._fix_sharepoint_links(text)
        
        # 7. Remove duplicate blank lines
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        return text.strip()
    
    def _fix_encoding(self, text: str) -> str:
        """Fix common encoding issues from OneNote exports"""
        # Try to detect actual encoding if it's bytes
        if isinstance(text, bytes):
            detected = chardet.detect(text)
            text = text.decode(detected['encoding'] or 'utf-8', errors='ignore')
        
        # Fix common mojibake patterns
        for bad, good in self.encoding_fixes:
            text = text.replace(bad, good)
        
        return text
    
    def _remove_html_artifacts(self, text: str) -> str:
        """Remove HTML tags and entities left by OneNote"""
        # Parse with BeautifulSoup to handle HTML
        soup = BeautifulSoup(text, 'html.parser')
        text = soup.get_text()
        
        # Remove HTML entities
        text = re.sub(r'&[a-z]+;', '', text)
        text = re.sub(r'&#\d+;', '', text)
        
        return text
    
    def _fix_markdown_formatting(self, text: str) -> str:
        """Fix broken markdown from OneNote export"""
        
        # Fix headers with missing spaces
        text = re.sub(r'^(#{1,6})([^\s#])', r'\1 \2', text, flags=re.MULTILINE)
        
        # Fix broken bold/italic
        text = re.sub(r'\*\*\s+([^\*]+)\s+\*\*', r'**\1**', text)
        text = re.sub(r'\*\s+([^\*]+)\s+\*', r'*\1*', text)
        
        # Fix broken lists
        text = re.sub(r'^([•·∙])\s*', r'- ', text, flags=re.MULTILINE)
        text = re.sub(r'^(\d+)\.\s*', r'\1. ', text, flags=re.MULTILINE)
        
        # Fix broken code blocks
        text = re.sub(r'```\s*\n\s*```', '', text)
        
        # Fix broken blockquotes
        text = re.sub(r'^>\s*$', '', text, flags=re.MULTILINE)
        
        return text
    
    def _clean_whitespace(self, text: str) -> str:
        """Clean up excessive whitespace"""
        
        # Remove trailing whitespace from lines
        text = re.sub(r'[ \t]+$', '', text, flags=re.MULTILINE)
        
        # Fix tabs to spaces
        text = text.replace('\t', '    ')
        
        # Remove zero-width spaces
        text = re.sub(r'[\u200b\u200c\u200d\ufeff]', '', text)
        
        # Normalize line endings
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        
        return text
    
    def _fix_sharepoint_links(self, text: str) -> str:
        """Fix broken SharePoint internal links"""
        
        # Fix broken markdown links
        text = re.sub(
            r'\[([^\]]+)\]\s*\(\s*([^\)]+)\s*\)',
            r'[\1](\2)',
            text
        )
        
        # Convert SharePoint URLs to readable format
        text = re.sub(
            r'https?://[^\s]+/sites/[^\s/]+/[^\s]+\.aspx',
            '[SharePoint Link]',
            text
        )
        
        return text
    
    def extract_metadata(self, text: str, source_path: str) -> dict:
        """Extract metadata from document"""
        
        metadata = {
            'source': source_path,
            'length': len(text),
            'has_code': bool(re.search(r'```', text)),
            'has_tables': bool(re.search(r'\|.*\|', text)),
            'heading_count': len(re.findall(r'^#{1,6}\s', text, re.MULTILINE)),
        }
        
        # Try to extract title from first heading
        title_match = re.search(r'^#\s+(.+)$', text, re.MULTILINE)
        if title_match:
            metadata['title'] = title_match.group(1).strip()
        
        # Try to extract date
        date_match = re.search(
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}[/-]\d{2}[/-]\d{2})',
            text
        )
        if date_match:
            metadata['date_mentioned'] = date_match.group(1)
        
        return metadata
