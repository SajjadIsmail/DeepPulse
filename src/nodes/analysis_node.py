"""
Analysis Node
Analyzes search results using AI models (Google Gemini or Perplexity).
Supports multi-model integration with dynamic provider selection.
Phase 8: Integrated Redis caching for analysis results.
Phase 9: Added Perplexity AI support for multi-model capability.
"""

from typing import List, Optional
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage
from openai import OpenAI
from config import get_settings
from src.core.state import AgentState, SearchResult
from src.core.cache import get_cache_client
import os


class AnalysisNode:
    """Node responsible for analyzing search results using AI models (Gemini or Perplexity)."""
    
    def __init__(self, provider: Optional[str] = None):
        """
        Initialize the analysis node with specified AI provider.
        
        Args:
            provider: AI provider to use ("gemini" or "perplexity"). If None, uses settings default.
        """
        settings = get_settings()
        self.provider = provider or settings.ai_provider
        
        # Initialize the appropriate LLM based on provider
        if self.provider == "perplexity":
            if not settings.perplexity_api_key:
                raise ValueError("Perplexity API key is required when using perplexity provider")
            
            self.perplexity_client = OpenAI(
                api_key=settings.perplexity_api_key,
                base_url="https://api.perplexity.ai"
            )
            self.model_name = settings.perplexity_model
            self.llm = None  # Perplexity uses direct API
            print(f"✅ Analysis node: Initialized with Perplexity ({self.model_name})")
            
        else:  # Default to Gemini
            self.llm = ChatGoogleGenerativeAI(
                model=settings.gemini_model,
                temperature=settings.temperature,
                max_tokens=settings.max_tokens,
                google_api_key=settings.google_api_key
            )
            self.model_name = settings.gemini_model
            self.perplexity_client = None
            print(f"✅ Analysis node: Initialized with Gemini ({self.model_name})")
        
        self.temperature = settings.temperature
        self.max_tokens = settings.max_tokens
        
        # Initialize cache client
        redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        cache_enabled = os.getenv('CACHE_ENABLED', 'true').lower() == 'true'
        self.cache = get_cache_client(redis_url)
        self.cache_enabled = cache_enabled and self.cache.is_connected()
        
        if self.cache_enabled:
            print("✅ Analysis node: Redis cache enabled")
        else:
            print("ℹ️  Analysis node: Cache disabled or unavailable")
    
    def create_analysis_prompt(self, state: AgentState) -> str:
        """
        Create a comprehensive prompt for the LLM to analyze search results.
        
        Args:
            state: Current agent state
            
        Returns:
            str: Formatted prompt for the LLM
        """
        query = state['query']
        search_results = state['search_results']
        iteration = state['current_iteration']
        
        # Format search results into context
        context = self._format_search_results(search_results)
        
        # Build the prompt
        prompt = f"""You are a research assistant tasked with providing comprehensive, well-researched answers.

**Research Question:**
{query}

**Information Gathered (After {iteration + 1} search iteration(s)):**
{context}

**Instructions:**
1. Analyze all the information provided above
2. Synthesize a comprehensive answer to the research question
3. Include specific facts, statistics, and examples from the sources
4. Cite sources using [Source: Title] format
5. Organize the information logically with clear sections
6. If information is contradictory, present different viewpoints
7. Be objective and fact-based
8. Use markdown formatting for better readability

**Important:**
- Only use information from the provided sources
- If information is insufficient, indicate what's missing
- Provide a well-structured, detailed response

Please provide your comprehensive analysis:"""

        return prompt
    
    def _format_search_results(self, results: List[SearchResult]) -> str:
        """
        Format search results into readable context for the LLM.
        
        Args:
            results: List of search results
            
        Returns:
            str: Formatted context string
        """
        if not results:
            return "No search results available."
        
        formatted = []
        max_content_length = 800  # Reduced to prevent context overflow
        
        for idx, result in enumerate(results, 1):
            content = result['content'][:max_content_length]
            if len(result['content']) > max_content_length:
                content += "..."
                
            formatted.append(f"""
--- Source {idx} ---
Title: {result['title']}
URL: {result['url']}
Content: {content}
""")
        
        # Limit total context size to prevent token overflow
        combined = "\n".join(formatted)
        max_total_length = 10000  # Approximately 2500 tokens
        
        if len(combined) > max_total_length:
            combined = combined[:max_total_length] + "\n\n[Additional sources truncated to prevent context overflow]"
        
        return combined
    
    def extract_citations(self, analysis: str, state: AgentState) -> List[str]:
        """
        Extract cited sources from the analysis.
        
        Args:
            analysis: The generated analysis text
            state: Current agent state
            
        Returns:
            List[str]: List of cited source titles
        """
        # Simple extraction - look for [Source: ...] patterns
        import re
        pattern = r'\[Source:\s*([^\]]+)\]'
        citations = re.findall(pattern, analysis)
        return citations
    
    def analyze(self, state: AgentState) -> str:
        """
        Perform analysis using selected LLM provider (Gemini or Perplexity) with retry logic.
        
        Args:
            state: Current agent state
            
        Returns:
            str: Generated analysis
        """
        import time
        
        max_retries = 3
        retry_delay = 1  # Start with 1 second
        
        for attempt in range(max_retries):
            try:
                print(f"  [DEBUG] Creating analysis prompt... (Attempt {attempt + 1}/{max_retries})")
                # Create prompt
                prompt = self.create_analysis_prompt(state)
                print(f"  [DEBUG] Prompt length: {len(prompt)} characters (~{len(prompt)//4} tokens)")
                
                # Route to appropriate provider
                if self.provider == "perplexity":
                    print(f"  [DEBUG] Calling Perplexity API ({self.model_name})...")
                    analysis = self._call_perplexity(prompt)
                else:  # gemini
                    print(f"  [DEBUG] Calling Gemini LLM ({self.model_name})...")
                    analysis = self._call_gemini(prompt)
                
                if not analysis or len(analysis) == 0:
                    print(f"  [WARNING] Empty analysis returned from LLM on attempt {attempt + 1}")
                    
                    # If not last attempt, retry
                    if attempt < max_retries - 1:
                        print(f"  [INFO] Retrying in {retry_delay} seconds...")
                        time.sleep(retry_delay)
                        retry_delay *= 2  # Exponential backoff
                        continue
                    else:
                        print(f"  [ERROR] All retry attempts exhausted. Returning error message.")
                        return "Error: LLM returned empty analysis after multiple attempts. This may be due to API rate limits or service issues."
                
                print(f"  [DEBUG] Response content preview: {analysis[:200]}...")
                return analysis
                
            except Exception as e:
                print(f"  [ERROR] Attempt {attempt + 1} failed: {str(e)}")
                
                if attempt < max_retries - 1:
                    print(f"  [INFO] Retrying in {retry_delay} seconds...")
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                else:
                    error_msg = f"Analysis error after {max_retries} attempts: {str(e)}"
                    print(f"  [ERROR] {error_msg}")
                    import traceback
                    traceback.print_exc()
                    return f"Error during analysis: {str(e)}"
        
        return "Error: Unexpected failure in analysis retry logic."
    
    def _call_gemini(self, prompt: str) -> str:
        """
        Call Gemini LLM via LangChain.
        
        Args:
            prompt: The analysis prompt
            
        Returns:
            str: Generated analysis
        """
        # Create messages
        messages = [
            SystemMessage(content="You are an expert research analyst who provides comprehensive, well-cited answers based on source material."),
            HumanMessage(content=prompt)
        ]
        
        # Get response from Gemini
        response = self.llm.invoke(messages)
        
        print(f"  [DEBUG] Response received. Type: {type(response)}")
        print(f"  [DEBUG] Response content length: {len(response.content) if hasattr(response, 'content') else 'N/A'}")
        
        # Extract content
        return response.content
    
    def _call_perplexity(self, prompt: str) -> str:
        """
        Call Perplexity AI API via OpenAI client.
        
        Args:
            prompt: The analysis prompt
            
        Returns:
            str: Generated analysis
        """
        # Create messages for Perplexity API
        messages = [
            {
                "role": "system",
                "content": "You are an expert research analyst who provides comprehensive, well-cited answers based on source material."
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
        
        # Call Perplexity API
        response = self.perplexity_client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            temperature=0.7,
            max_tokens=4000
        )
        
        print(f"  [DEBUG] Response received. Type: {type(response)}")
        
        # Extract content from response
        analysis = response.choices[0].message.content
        print(f"  [DEBUG] Response content length: {len(analysis) if analysis else 'N/A'}")
        
        return analysis
    
    def __call__(self, state: AgentState) -> AgentState:
        """
        Execute the analysis node with caching.
        
        Args:
            state: Current agent state
            
        Returns:
            AgentState: Updated state with analysis
        """
        try:
            print(f"\n=== Analysis Node (Iteration {state['current_iteration'] + 1}) ===")
            print(f"Search results to analyze: {len(state['search_results'])}")
            
            # Check cache first
            cached_analysis = None
            if self.cache_enabled:
                cached_data = self.cache.get_cached_analysis(
                    state['query'],
                    state['current_iteration']
                )
                
                if cached_data:
                    cached_analysis = cached_data.get('analysis', '')
                    print(f"✅ Cache HIT: Using cached analysis ({len(cached_analysis)} characters)")
            
            # Perform analysis if not cached
            if cached_analysis:
                analysis = cached_analysis
            else:
                if self.cache_enabled:
                    print("❌ Cache MISS: Generating fresh analysis")
                
                analysis = self.analyze(state)
                print(f"Analysis generated: {len(analysis)} characters")
                
                # Cache the analysis
                if self.cache_enabled and analysis and len(analysis) > 0:
                    metadata = {
                        'iteration': state['current_iteration'],
                        'sources_count': len(state['search_results']),
                        'length': len(analysis)
                    }
                    self.cache.cache_analysis(
                        state['query'],
                        state['current_iteration'],
                        analysis,
                        metadata
                    )
                    print(f"💾 Cached analysis for iteration {state['current_iteration'] + 1}")
            
            # Update state
            state['analysis'] = analysis
            state['iteration_analyses'].append(analysis)
            
            # Extract and update citations
            citations = self.extract_citations(analysis, state)
            
            print(f"Citations found: {len(citations)}")
            print("=== Analysis Complete ===\n")
            
            return state
            
        except Exception as e:
            error_msg = f"Analysis node error: {str(e)}"
            state['errors'].append(error_msg)
            print(error_msg)
            import traceback
            traceback.print_exc()
            return state


# Convenience function for use in LangGraph
def analysis_node(state: AgentState) -> AgentState:
    """
    Analysis node function for LangGraph integration.
    
    Args:
        state: Current agent state
        
    Returns:
        AgentState: Updated state
    """
    node = AnalysisNode()
    return node(state)
