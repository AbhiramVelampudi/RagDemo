import re
from typing import List, Dict, Any
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document


class SmartChunker:
    """
    Context-aware chunking that respects document structure.
    Perfect for messy SharePoint/OneNote exports.
    """
    
    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
        min_chunk_size: int = 100
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size
        
        # Separators that respect markdown structure
        self.separators = [
            "\n\n# ",      # H1 headers (highest priority)
            "\n\n## ",     # H2 headers
            "\n\n### ",    # H3 headers
            "\n\n",        # Paragraphs
            "\n",          # Lines
            ". ",          # Sentences
            " ",           # Words
            ""             # Characters (last resort)
        ]
    
    def chunk_document(
        self,
        text: str,
        metadata: Dict[str, Any]
    ) -> List[Document]:
        """
        Intelligently chunk a document while preserving context.
        
        Args:
            text: Clean markdown text
            metadata: Document metadata
            
        Returns:
            List of LangChain Document objects
        """
        # Pre-process to identify structure
        sections = self._identify_sections(text)
        
        # Chunk each section with context
        chunks = []
        for section_idx, section in enumerate(sections):
            section_chunks = self._chunk_section(
                section['content'],
                section['header'],
                section_idx,
                metadata
            )
            chunks.extend(section_chunks)
        
        return chunks
    
    def _identify_sections(self, text: str) -> List[Dict[str, str]]:
        """Identify major sections by headers"""
        
        sections = []
        lines = text.split('\n')
        current_header = None
        current_content = []
        
        for line in lines:
            # Check if it's a header
            header_match = re.match(r'^(#{1,3})\s+(.+)$', line)
            
            if header_match:
                # Save previous section
                if current_content:
                    sections.append({
                        'header': current_header,
                        'content': '\n'.join(current_content).strip()
                    })
                
                # Start new section
                current_header = header_match.group(2).strip()
                current_content = [line]
            else:
                current_content.append(line)
        
        # Don't forget the last section
        if current_content:
            sections.append({
                'header': current_header or "Introduction",
                'content': '\n'.join(current_content).strip()
            })
        
        return sections
    
    def _chunk_section(
        self,
        content: str,
        header: str,
        section_idx: int,
        base_metadata: Dict[str, Any]
    ) -> List[Document]:
        """Chunk a section with preserved context"""
        
        if not content.strip():
            return []
        
        # Use LangChain's splitter with our separators
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=self.separators,
            is_separator_regex=False
        )
        
        chunks = splitter.split_text(content)
        
        # Filter out tiny chunks
        chunks = [c for c in chunks if len(c) >= self.min_chunk_size]
        
        # Create Document objects with enhanced metadata
        documents = []
        for chunk_idx, chunk in enumerate(chunks):
            # Prepend header for context
            if header and not chunk.startswith('#'):
                chunk_with_context = f"## {header}\n\n{chunk}"
            else:
                chunk_with_context = chunk
            
            metadata = {
                **base_metadata,
                'section': header or "Introduction",
                'section_idx': section_idx,
                'chunk_idx': chunk_idx,
                'total_chunks_in_section': len(chunks),
                'chunk_size': len(chunk),
            }
            
            documents.append(Document(
                page_content=chunk_with_context,
                metadata=metadata
            ))
        
        return documents
    
    def merge_small_chunks(self, documents: List[Document]) -> List[Document]:
        """Merge chunks that are too small to be useful"""
        
        if not documents:
            return []
        
        merged = []
        buffer = None
        
        for doc in documents:
            if len(doc.page_content) < self.min_chunk_size:
                if buffer is None:
                    buffer = doc
                else:
                    # Merge with buffer
                    buffer.page_content += "\n\n" + doc.page_content
                    buffer.metadata['chunk_size'] = len(buffer.page_content)
            else:
                # Add buffer if exists
                if buffer:
                    if len(buffer.page_content) >= self.min_chunk_size:
                        merged.append(buffer)
                    buffer = None
                
                merged.append(doc)
        
        # Don't forget remaining buffer
        if buffer and len(buffer.page_content) >= self.min_chunk_size:
            merged.append(buffer)
        
        return merged
    
    def get_chunk_statistics(self, documents: List[Document]) -> Dict[str, Any]:
        """Get statistics about chunks"""
        
        if not documents:
            return {}
        
        sizes = [len(doc.page_content) for doc in documents]
        sections = set(doc.metadata.get('section') for doc in documents)
        
        return {
            'total_chunks': len(documents),
            'total_characters': sum(sizes),
            'avg_chunk_size': sum(sizes) / len(sizes),
            'min_chunk_size': min(sizes),
            'max_chunk_size': max(sizes),
            'unique_sections': len(sections),
            'sections': list(sections)
        }
