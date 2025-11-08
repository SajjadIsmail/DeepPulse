"""
Utility Functions
Helper functions for source management, formatting, and validation.
"""

from typing import List, Dict, Set
from urllib.parse import urlparse
import re


def validate_url(url: str) -> bool:
    """
    Validate if a string is a proper URL.
    
    Args:
        url: URL string to validate
        
    Returns:
        bool: True if valid URL, False otherwise
    """
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False


def extract_domain(url: str) -> str:
    """
    Extract domain from URL.
    
    Args:
        url: Full URL
        
    Returns:
        str: Domain name
    """
    try:
        parsed = urlparse(url)
        return parsed.netloc
    except Exception:
        return ""


def deduplicate_by_url(sources: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """
    Remove duplicate sources based on URL.
    
    Args:
        sources: List of source dictionaries
        
    Returns:
        List[Dict[str, str]]: Deduplicated sources
    """
    seen_urls: Set[str] = set()
    unique_sources = []
    
    for source in sources:
        url = source.get('url', '')
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_sources.append(source)
    
    return unique_sources


def deduplicate_by_domain(sources: List[Dict[str, str]], max_per_domain: int = 3) -> List[Dict[str, str]]:
    """
    Limit sources from the same domain.
    
    Args:
        sources: List of source dictionaries
        max_per_domain: Maximum sources allowed per domain
        
    Returns:
        List[Dict[str, str]]: Filtered sources
    """
    domain_count: Dict[str, int] = {}
    filtered_sources = []
    
    for source in sources:
        url = source.get('url', '')
        if not url:
            continue
        
        domain = extract_domain(url)
        count = domain_count.get(domain, 0)
        
        if count < max_per_domain:
            filtered_sources.append(source)
            domain_count[domain] = count + 1
    
    return filtered_sources


def format_source_list(sources: List[Dict[str, str]], numbered: bool = True) -> str:
    """
    Format sources into a readable markdown list.
    
    Args:
        sources: List of source dictionaries
        numbered: Whether to use numbered list
        
    Returns:
        str: Formatted markdown string
    """
    if not sources:
        return "*No sources available*"
    
    lines = []
    for idx, source in enumerate(sources, 1):
        title = source.get('title', 'Untitled')
        url = source.get('url', '#')
        
        if numbered:
            lines.append(f"{idx}. [{title}]({url})")
        else:
            lines.append(f"- [{title}]({url})")
    
    return "\n".join(lines)


def truncate_text(text: str, max_length: int = 500, suffix: str = "...") -> str:
    """
    Truncate text to maximum length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated
        
    Returns:
        str: Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def extract_key_terms(text: str, max_terms: int = 10) -> List[str]:
    """
    Extract key terms from text (simple implementation).
    
    Args:
        text: Input text
        max_terms: Maximum number of terms to extract
        
    Returns:
        List[str]: List of key terms
    """
    # Remove common words
    common_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been',
        'be', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
        'could', 'should', 'may', 'might', 'can', 'this', 'that', 'these',
        'those', 'it', 'its', 'they', 'them', 'their'
    }
    
    # Extract words
    words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
    
    # Filter and count
    word_freq: Dict[str, int] = {}
    for word in words:
        if word not in common_words:
            word_freq[word] = word_freq.get(word, 0) + 1
    
    # Sort by frequency
    sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
    
    # Return top terms
    return [word for word, _ in sorted_words[:max_terms]]


def format_markdown_sections(content: str) -> str:
    """
    Ensure proper markdown formatting with sections.
    
    Args:
        content: Raw content
        
    Returns:
        str: Properly formatted markdown
    """
    # Ensure proper spacing around headers
    content = re.sub(r'\n(#{1,6})\s', r'\n\n\1 ', content)
    
    # Ensure proper spacing around lists
    content = re.sub(r'\n([*-])\s', r'\n\n\1 ', content)
    
    # Remove multiple consecutive blank lines
    content = re.sub(r'\n{3,}', '\n\n', content)
    
    return content.strip()


def calculate_content_similarity(text1: str, text2: str) -> float:
    """
    Calculate simple similarity between two texts (Jaccard similarity).
    
    Args:
        text1: First text
        text2: Second text
        
    Returns:
        float: Similarity score (0-1)
    """
    # Extract word sets
    words1 = set(re.findall(r'\b[a-zA-Z]{3,}\b', text1.lower()))
    words2 = set(re.findall(r'\b[a-zA-Z]{3,}\b', text2.lower()))
    
    if not words1 or not words2:
        return 0.0
    
    # Calculate Jaccard similarity
    intersection = len(words1.intersection(words2))
    union = len(words1.union(words2))
    
    return intersection / union if union > 0 else 0.0


def merge_sources(sources_list: List[List[Dict[str, str]]]) -> List[Dict[str, str]]:
    """
    Merge multiple source lists and deduplicate.
    
    Args:
        sources_list: List of source lists
        
    Returns:
        List[Dict[str, str]]: Merged and deduplicated sources
    """
    all_sources = []
    for sources in sources_list:
        all_sources.extend(sources)
    
    return deduplicate_by_url(all_sources)
