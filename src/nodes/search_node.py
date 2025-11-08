"""
Web Search Node
Performs web searches using Tavily API and processes results.
Phase 8: Integrated Redis caching for search results.
Phase 10: Implemented dynamic query refinement with AI-driven gap analysis.
"""

from typing import List, Dict, Any, Optional
from tavily import TavilyClient
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage
from openai import OpenAI
from config import get_settings
from src.core.state import AgentState, SearchResult
from src.core.cache import get_cache_client
import os


class WebSearchNode:
    """Node responsible for performing web searches using Tavily API with dynamic query refinement."""
    
    def __init__(self, provider: Optional[str] = None):
        """Initialize the web search node with Tavily client, cache, and LLM for query refinement."""
        settings = get_settings()
        self.client = TavilyClient(api_key=settings.tavily_api_key)
        self.max_results = settings.search_max_results
        
        # Initialize AI provider for dynamic query generation
        self.provider = provider or settings.ai_provider
        
        if self.provider == "perplexity":
            if settings.perplexity_api_key:
                self.perplexity_client = OpenAI(
                    api_key=settings.perplexity_api_key,
                    base_url="https://api.perplexity.ai"
                )
                self.model_name = settings.perplexity_model
                self.llm = None
                print(f"✅ Search node: Initialized with Perplexity ({self.model_name})")
            else:
                print("⚠️ Search node: Perplexity API key not found, using template-based queries")
                self.perplexity_client = None
                self.llm = None
                self.model_name = None
        else:  # Default to Gemini
            if settings.google_api_key:
                self.llm = ChatGoogleGenerativeAI(
                    model=settings.gemini_model,
                    temperature=0.3,  # Lower temperature for focused query generation
                    max_tokens=200,  # Shorter responses for query generation
                    google_api_key=settings.google_api_key
                )
                self.model_name = settings.gemini_model
                self.perplexity_client = None
                print(f"✅ Search node: Initialized with Gemini ({self.model_name})")
            else:
                print("⚠️ Search node: Google API key not found, using template-based queries")
                self.llm = None
                self.perplexity_client = None
                self.model_name = None
        
        # Initialize cache client
        redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        cache_enabled = os.getenv('CACHE_ENABLED', 'true').lower() == 'true'
        self.cache = get_cache_client(redis_url)
        self.cache_enabled = cache_enabled and self.cache.is_connected()
        
        if self.cache_enabled:
            print("✅ Search node: Redis cache enabled")
        else:
            print("ℹ️ Search node: Cache disabled or unavailable")
    
    def generate_search_query(self, state: AgentState) -> str:
        """
        Generate an optimized search query using AI-driven gap analysis.
        
        For the first iteration, use the original query.
        For subsequent iterations, analyze gaps in current knowledge and generate targeted queries.
        
        Args:
            state: Current agent state
            
        Returns:
            str: Optimized search query
        """
        original_query = state['query']
        iteration = state['current_iteration']
        
        # First iteration: use original query
        if iteration == 0:
            print("🔍 Using original query")
            return original_query
        
        # Subsequent iterations: Use AI to analyze gaps and generate targeted query
        analysis = state.get('analysis', '')
        
        if (self.llm or self.perplexity_client) and analysis:
            try:
                refined_query = self._generate_ai_query(original_query, analysis, iteration)
                if refined_query:
                    print(f"🤖 AI-generated query based on gap analysis")
                    return refined_query
            except Exception as e:
                print(f"⚠️ AI query generation failed: {str(e)}, falling back to template")
        
        # Fallback: Use template-based variations
        print("📋 Using template-based query variation")
        return self._generate_template_query(original_query, iteration)
    
    def _generate_ai_query(self, original_query: str, analysis: str, iteration: int) -> Optional[str]:
        """
        Use AI to analyze current analysis and generate a targeted search query.
        
        Args:
            original_query: The original research question
            analysis: Current analysis text
            iteration: Current iteration number
            
        Returns:
            Optional[str]: AI-generated search query or None if generation fails
        """
        # Extract potential gaps from analysis
        prompt = f"""You are a research assistant helping to refine search queries.

**Original Research Question:**
{original_query}

**Current Analysis (Iteration {iteration}):**
{analysis[:2000]}...

**Task:**
Analyze the current research findings and identify what information is missing or insufficient.
Generate ONE specific, targeted search query that will help fill the most critical gap.

**Instructions:**
1. Identify what key information is missing or needs more depth
2. Generate a search query (max 10 words) that directly targets this gap
3. Make it specific and actionable
4. Return ONLY the search query, nothing else

**Search Query:**"""

        try:
            if self.perplexity_client:
                # Use Perplexity API
                response = self.perplexity_client.chat.completions.create(
                    model=self.model_name,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.3,
                    max_tokens=100
                )
                query = response.choices[0].message.content.strip()
            else:
                # Use Gemini via LangChain
                messages = [HumanMessage(content=prompt)]
                response = self.llm.invoke(messages)
                query = response.content.strip()
            
            # Clean up the query
            query = query.replace('"', '').replace("'", '').strip()
            
            # Validate query length
            if len(query.split()) > 15:
                # Too long, extract first 10 words
                query = ' '.join(query.split()[:10])
            
            return query if query else None
            
        except Exception as e:
            print(f"AI query generation error: {str(e)}")
            return None
    
    def _generate_template_query(self, original_query: str, iteration: int) -> str:
        """
        Generate a template-based query variation as fallback.
        
        Args:
            original_query: The original research question
            iteration: Current iteration number
            
        Returns:
            str: Template-based search query
        """
        variations = [
            f"{original_query} latest research",
            f"{original_query} detailed analysis",
            f"{original_query} expert insights",
            f"{original_query} comprehensive guide",
            f"{original_query} recent developments"
        ]
        
        # Use modulo to cycle through variations
        return variations[iteration % len(variations)]
    
    def search(self, query: str) -> List[SearchResult]:
        """
        Perform a web search using Tavily API with retry logic.
        
        Args:
            query: The search query
            
        Returns:
            List[SearchResult]: List of search results
        """
        import time
        
        max_retries = 3
        retry_delay = 1  # Start with 1 second
        
        for attempt in range(max_retries):
            try:
                # Perform the search
                response = self.client.search(
                    query=query,
                    max_results=self.max_results,
                    search_depth="advanced",  # Use advanced search for better quality
                    include_answer=False,
                    include_raw_content=False
                )
                
                # Process results
                results: List[SearchResult] = []
                for item in response.get('results', []):
                    result = SearchResult(
                        title=item.get('title', 'Untitled'),
                        url=item.get('url', ''),
                        content=item.get('content', ''),
                        score=item.get('score', None)
                    )
                    results.append(result)
                
                return results
                
            except Exception as e:
                print(f"Search error (attempt {attempt + 1}/{max_retries}): {str(e)}")
                
                if attempt < max_retries - 1:
                    print(f"Retrying in {retry_delay} seconds...")
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                else:
                    print(f"All retry attempts exhausted for search")
                    return []
        
        return []
    
    def filter_results(self, results: List[SearchResult]) -> List[SearchResult]:
        """
        Filter and rank search results by relevance.
        
        Args:
            results: Raw search results
            
        Returns:
            List[SearchResult]: Filtered and ranked results
        """
        # Filter out results with no content
        filtered = [r for r in results if r['content'] and len(r['content']) > 50]
        
        # Sort by score if available
        if filtered and filtered[0]['score'] is not None:
            filtered.sort(key=lambda x: x['score'] or 0, reverse=True)
        
        return filtered
    
    def __call__(self, state: AgentState) -> AgentState:
        """
        Execute the web search node with caching.
        
        Args:
            state: Current agent state
            
        Returns:
            AgentState: Updated state with search results
        """
        try:
            print(f"\n=== Search Node (Iteration {state['current_iteration'] + 1}) ===")
            
            # Generate search query
            search_query = self.generate_search_query(state)
            state['search_queries'].append(search_query)
            
            print(f"Search query: {search_query}")
            
            # Check cache first
            cached_results = None
            if self.cache_enabled:
                cached_results = self.cache.get_cached_search_results(
                    state['query'],  # Use original query for cache key
                    state['current_iteration']
                )
                
                if cached_results:
                    print(f"✅ Cache HIT: Using cached search results ({len(cached_results)} results)")
                    # Convert cached dict results back to SearchResult format
                    filtered_results = [
                        SearchResult(
                            title=r.get('title', 'Untitled'),
                            url=r.get('url', ''),
                            content=r.get('content', ''),
                            score=r.get('score')
                        ) for r in cached_results
                    ]
                else:
                    print("❌ Cache MISS: Performing fresh search")
            
            # Perform search if not cached
            if cached_results is None:
                raw_results = self.search(search_query)
                print(f"Raw results: {len(raw_results)}")
                
                # Filter results
                filtered_results = self.filter_results(raw_results)
                print(f"Filtered results: {len(filtered_results)}")
                
                # Cache the results
                if self.cache_enabled and filtered_results:
                    # Convert SearchResult to dict for caching
                    cache_data = [
                        {
                            'title': r['title'],
                            'url': r['url'],
                            'content': r['content'],
                            'score': r['score']
                        } for r in filtered_results
                    ]
                    self.cache.cache_search_results(
                        state['query'],
                        state['current_iteration'],
                        cache_data
                    )
                    print(f"💾 Cached search results for iteration {state['current_iteration'] + 1}")
            
            # FIXED: Clear previous iteration's search_results to avoid context overflow
            # This ensures each iteration only analyzes fresh results
            state['search_results'] = filtered_results
            state['total_sources_found'] += len(filtered_results)
            
            # Extract unique sources
            for result in filtered_results:
                source = {
                    'title': result['title'],
                    'url': result['url']
                }
                # Avoid duplicates
                if source not in state['sources']:
                    state['sources'].append(source)
            
            print(f"Total sources now: {len(state['search_results'])}")
            print("=== Search Complete ===\n")
            
            return state
            
        except Exception as e:
            error_msg = f"Web search error: {str(e)}"
            state['errors'].append(error_msg)
            print(error_msg)
            import traceback
            traceback.print_exc()
            return state


# Convenience function for use in LangGraph
def web_search_node(state: AgentState) -> AgentState:
    """
    Web search node function for LangGraph integration.
    
    Args:
        state: Current agent state
        
    Returns:
        AgentState: Updated state
    """
    node = WebSearchNode()
    return node(state)
