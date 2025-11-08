"""
Deep Research AI Agent - Main Streamlit Application
A multi-agent system that performs iterative web research and provides comprehensive answers.
"""

import streamlit as st
import asyncio
import logging
from datetime import datetime
from io import BytesIO
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from config import get_settings, validate_api_keys
from src.agent import create_agent
from src.core.state import format_sources
from src.core.database import get_db

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def generate_markdown_export(state: dict, query: str) -> str:
    """Generate markdown export of research results."""
    logger.info("Generating Markdown export")
    logger.debug(f"State keys: {state.keys()}")
    logger.debug(f"Analysis present: {'analysis' in state}, Length: {len(state.get('analysis', ''))}")
    
    lines = [
        f"# Research Results: {query}",
        f"\n**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"\n**Iterations:** {state.get('current_iteration', 0)}",
        f"\n**Sources Found:** {len(state.get('sources', []))}",
        "\n---\n",
        "## Final Analysis\n",
        state.get('analysis', 'No analysis available.'),
        "\n\n---\n",
        "## Iteration Details\n"
    ]
    
    # Add iteration-by-iteration results
    iteration_analyses = state.get('iteration_analyses', [])
    search_queries = state.get('search_queries', [])
    
    for idx, iter_analysis in enumerate(iteration_analyses, 1):
        iter_query = search_queries[idx - 1] if idx <= len(search_queries) else "N/A"
        lines.append(f"\n### Iteration {idx}")
        lines.append(f"\n**Search Query:** `{iter_query}`\n")
        lines.append(iter_analysis)
        lines.append("\n")
    
    # Add sources
    lines.append("\n---\n\n## Sources\n")
    if state.get('sources'):
        lines.append(format_sources(state['sources']))
    else:
        lines.append("No sources found.")
    
    # Add metadata
    lines.append("\n\n---\n\n## Research Metadata\n")
    lines.append(f"- **Total Iterations:** {state.get('current_iteration', 0)}")
    lines.append(f"- **Total Sources Found:** {state.get('total_sources_found', 0)}")
    lines.append(f"- **Unique Sources:** {len(state.get('sources', []))}")
    lines.append(f"- **Search Queries:** {len(state.get('search_queries', []))}")
    
    started = state.get('started_at', 'N/A')
    completed = state.get('completed_at', 'N/A')
    if started != 'N/A' and completed != 'N/A' and started and completed:
        try:
            start_dt = datetime.fromisoformat(started)
            end_dt = datetime.fromisoformat(completed)
            duration = (end_dt - start_dt).total_seconds()
            lines.append(f"- **Duration:** {duration:.1f}s")
        except (ValueError, TypeError):
            pass
    
    return "\n".join(lines)


def generate_text_export(state: dict, query: str) -> str:
    """Generate plain text export of research results."""
    logger.info("Generating Text export")
    logger.debug(f"Analysis length: {len(state.get('analysis', ''))}")
    
    lines = [
        "=" * 80,
        f"RESEARCH RESULTS: {query}",
        "=" * 80,
        f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Iterations: {state.get('current_iteration', 0)}",
        f"Sources Found: {len(state.get('sources', []))}",
        "\n" + "=" * 80,
        "\nFINAL ANALYSIS",
        "=" * 80,
        "\n" + state.get('analysis', 'No analysis available.'),
        "\n\n" + "=" * 80,
        "ITERATION DETAILS",
        "=" * 80
    ]
    
    # Add iteration-by-iteration results
    iteration_analyses = state.get('iteration_analyses', [])
    search_queries = state.get('search_queries', [])
    
    for idx, iter_analysis in enumerate(iteration_analyses, 1):
        iter_query = search_queries[idx - 1] if idx <= len(search_queries) else "N/A"
        lines.append(f"\n--- Iteration {idx} ---")
        lines.append(f"Search Query: {iter_query}")
        lines.append("-" * 40)
        lines.append(iter_analysis)
        lines.append("")
    
    # Add sources
    lines.append("\n" + "=" * 80)
    lines.append("SOURCES")
    lines.append("=" * 80 + "\n")
    
    if state.get('sources'):
        for idx, source in enumerate(state['sources'], 1):
            lines.append(f"{idx}. {source.get('title', 'Untitled')}")
            lines.append(f"   URL: {source.get('url', 'N/A')}")
            if source.get('content'):
                content_preview = source['content'][:150] + "..." if len(source['content']) > 150 else source['content']
                lines.append(f"   Preview: {content_preview}")
            lines.append("")
    else:
        lines.append("No sources found.")
    
    # Add metadata
    lines.append("\n" + "=" * 80)
    lines.append("RESEARCH METADATA")
    lines.append("=" * 80)
    lines.append(f"Total Iterations: {state.get('current_iteration', 0)}")
    lines.append(f"Total Sources Found: {state.get('total_sources_found', 0)}")
    lines.append(f"Unique Sources: {len(state.get('sources', []))}")
    lines.append(f"Search Queries: {len(state.get('search_queries', []))}")
    
    started = state.get('started_at', 'N/A')
    completed = state.get('completed_at', 'N/A')
    if started != 'N/A' and completed != 'N/A' and started and completed:
        try:
            start_dt = datetime.fromisoformat(started)
            end_dt = datetime.fromisoformat(completed)
            duration = (end_dt - start_dt).total_seconds()
            lines.append(f"Duration: {duration:.1f}s")
        except (ValueError, TypeError):
            pass
    
    lines.append("=" * 80)
    
    return "\n".join(lines)


def generate_pdf_export(state: dict, query: str) -> BytesIO:
    """Generate PDF export of research results with professional styling."""
    logger.info("Generating PDF export")
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                           rightMargin=72, leftMargin=72,
                           topMargin=72, bottomMargin=18)
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Define styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1f77b4'),
        spaceAfter=30,
        alignment=TA_CENTER
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=colors.HexColor('#2ca02c'),
        spaceAfter=12,
        spaceBefore=12
    )
    
    subheading_style = ParagraphStyle(
        'CustomSubHeading',
        parent=styles['Heading3'],
        fontSize=14,
        textColor=colors.HexColor('#ff7f0e'),
        spaceAfter=10,
        spaceBefore=10
    )
    
    body_style = ParagraphStyle(
        'CustomBody',
        parent=styles['BodyText'],
        fontSize=11,
        alignment=TA_JUSTIFY,
        spaceAfter=10
    )
    
    # Title
    elements.append(Paragraph("Deep Research AI Agent", title_style))
    elements.append(Paragraph(f"Research Report: {query}", heading_style))
    elements.append(Spacer(1, 0.2*inch))
    
    # Metadata table
    metadata_data = [
        ['Generated:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
        ['Iterations:', str(state.get('current_iteration', 0))],
        ['Total Sources:', str(len(state.get('sources', [])))],
        ['Unique Sources:', str(len(set([s.get('url', '') for s in state.get('sources', [])])))],
    ]
    
    # Add duration if available
    started = state.get('started_at', 'N/A')
    completed = state.get('completed_at', 'N/A')
    if started != 'N/A' and completed != 'N/A' and started and completed:
        try:
            start_dt = datetime.fromisoformat(started)
            end_dt = datetime.fromisoformat(completed)
            duration = (end_dt - start_dt).total_seconds()
            metadata_data.append(['Duration:', f'{duration:.1f}s'])
        except (ValueError, TypeError):
            pass
    
    metadata_table = Table(metadata_data, colWidths=[2*inch, 4*inch])
    metadata_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f0f0f0')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey)
    ]))
    
    elements.append(metadata_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Final Analysis
    elements.append(Paragraph("Final Analysis", heading_style))
    analysis_text = state.get('analysis', 'No analysis available.')
    # Clean markdown for PDF
    analysis_text = analysis_text.replace('**', '').replace('##', '').replace('#', '')
    for para in analysis_text.split('\n\n'):
        if para.strip():
            elements.append(Paragraph(para.strip(), body_style))
    
    elements.append(Spacer(1, 0.2*inch))
    elements.append(PageBreak())
    
    # Iteration Details
    elements.append(Paragraph("Research Iterations", heading_style))
    iteration_analyses = state.get('iteration_analyses', [])
    search_queries = state.get('search_queries', [])
    
    for idx, iter_analysis in enumerate(iteration_analyses, 1):
        iter_query = search_queries[idx - 1] if idx <= len(search_queries) else "N/A"
        
        elements.append(Paragraph(f"Iteration {idx}", subheading_style))
        elements.append(Paragraph(f"<b>Search Query:</b> {iter_query}", body_style))
        
        # Clean markdown
        clean_analysis = iter_analysis.replace('**', '').replace('##', '').replace('#', '')
        for para in clean_analysis.split('\n\n'):
            if para.strip():
                elements.append(Paragraph(para.strip(), body_style))
        
        elements.append(Spacer(1, 0.2*inch))
    
    # Sources
    elements.append(PageBreak())
    elements.append(Paragraph("Sources", heading_style))
    
    sources = state.get('sources', [])
    for idx, source in enumerate(sources, 1):
        source_title = source.get('title', 'Untitled')
        source_url = source.get('url', 'N/A')
        
        elements.append(Paragraph(f"<b>{idx}. {source_title}</b>", body_style))
        elements.append(Paragraph(f"<font color='blue'><u>{source_url}</u></font>", body_style))
        
        if source.get('content'):
            preview = source['content'][:200] + "..." if len(source['content']) > 200 else source['content']
            elements.append(Paragraph(preview, body_style))
        
        elements.append(Spacer(1, 0.1*inch))
    
    # Build PDF
    doc.build(elements)
    buffer.seek(0)
    
    logger.info("PDF export generated successfully")
    return buffer


def generate_query_suggestions(analysis: str, query: str, model_name: str = "gemini-2.5-flash") -> list:
    """Generate follow-up query suggestions based on the analysis."""
    logger.info("Generating query suggestions")
    
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        from config import get_settings
        
        settings = get_settings()
        llm = ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=settings.google_api_key,
            temperature=0.7
        )
        
        prompt = f"""Based on this research query and analysis, suggest 3 interesting follow-up questions that would deepen understanding of the topic.

Original Query: {query}

Analysis Summary:
{analysis[:1000]}...

Please provide exactly 3 follow-up questions that:
1. Explore related aspects not fully covered
2. Go deeper into specific mentioned topics
3. Connect to broader implications or applications

Format: Return only the 3 questions, one per line, without numbering."""
        
        response = llm.invoke(prompt)
        suggestions = [q.strip() for q in response.content.strip().split('\n') if q.strip()][:3]
        
        logger.info(f"Generated {len(suggestions)} query suggestions")
        return suggestions
        
    except Exception as e:
        logger.error(f"Error generating query suggestions: {e}")
        return []


def main():
    """Main application entry point."""
    
    # Page configuration
    st.set_page_config(
        page_title="Deep Research AI Agent",
        page_icon="🔍",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Load settings
    try:
        settings = get_settings()
    except Exception as e:
        st.error(f"❌ Configuration Error: {str(e)}")
        st.info("Please create a `.env` file based on `.env.example` with your API keys.")
        st.stop()
    
    # Validate API keys
    if not validate_api_keys(settings):
        st.error("❌ API Keys Missing")
        st.warning(
            "Please configure your API keys in the `.env` file:\n\n"
            "1. Copy `.env.example` to `.env`\n"
            "2. Add your Google API key (for Gemini)\n"
            "3. Add your Tavily API key\n"
            "4. Restart the application"
        )
        st.stop()
    
    # Header
    st.title("🔍 Deep Research AI Agent")
    st.markdown(
        "An intelligent research assistant that performs multi-iteration web searches "
        "and provides comprehensive, well-cited answers."
    )
    
    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Settings")
        
        # AI Provider Selection
        st.markdown("### 🤖 AI Provider")
        
        ai_provider = st.selectbox(
            "Provider",
            options=["gemini", "perplexity"],
            format_func=lambda x: "Google Gemini" if x == "gemini" else "Perplexity AI",
            index=0,
            help="Select the AI provider for analysis"
        )
        
        if ai_provider == "gemini":
            model_name = st.selectbox(
                "Model",
                options=["gemini-2.5-flash", "gemini-2.5-pro"],
                index=0,
                help="Select the Google Gemini model to use"
            )
        else:  # perplexity
            model_name = st.selectbox(
                "Model",
                options=[
                    "sonar",
                    "llama-3.1-sonar-large-128k-online",
                    "llama-3.1-sonar-small-128k-online"
                ],
                index=0,
                help="Select the Perplexity model to use"
            )
        
        st.divider()
        
        # Research Depth
        st.markdown("### 🔍 Research Depth")
        
        max_iterations = st.slider(
            "Iterations",
            min_value=1,
            max_value=5,
            value=3,
            help="Number of search-analysis iterations to perform"
        )
        
        st.divider()
        
        # Streaming option
        st.markdown("### ⚡ Display Options")
        
        enable_streaming = st.checkbox(
            "Enable Real-time Updates",
            value=True,
            help="Show live updates as each iteration completes"
        )
        
        st.divider()
        
        # Analytics Dashboard
        st.markdown("### 📊 Analytics Dashboard")
        
        db = get_db()
        stats = db.get_statistics()
        
        if stats['total_queries'] > 0:
            # Display key metrics
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Total Queries", stats['total_queries'])
                st.metric("Avg Iterations", stats['avg_iterations'])
            with col2:
                st.metric("Total Iterations", stats['total_iterations'])
                st.metric("Avg Sources", stats['avg_sources'])
            
            # Additional insights
            with st.expander("📈 Detailed Insights"):
                # Calculate efficiency
                if stats['avg_iterations'] > 0:
                    sources_per_iteration = stats['avg_sources'] / stats['avg_iterations']
                    st.metric("Sources per Iteration", f"{sources_per_iteration:.1f}")
                
                # Cost estimation (approximate)
                # Gemini Flash: ~$0.000125 per 1K characters input
                # Estimate 2000 chars input + 1000 chars output per iteration
                estimated_cost_per_query = stats['avg_iterations'] * 0.0004  # Very rough estimate
                total_estimated_cost = stats['total_queries'] * estimated_cost_per_query
                
                st.metric("Est. Cost/Query", f"${estimated_cost_per_query:.4f}")
                st.metric("Est. Total Cost", f"${total_estimated_cost:.3f}")
                
                st.info("💡 Cost estimates are approximate and based on average usage patterns")
        else:
            st.info("No data yet. Start researching to see analytics!")
        
        st.divider()
        
        # Query History (Persistent Database)
        st.markdown("### 📜 Query History")
        
        # Get database instance
        db = get_db()
        
        # Get recent queries from database
        recent_queries = db.get_recent_queries(limit=10)
        
        if recent_queries:
            st.markdown(f"**Saved queries:** {len(recent_queries)}")
            
            # Add search box
            search_term = st.text_input("🔍 Search history", placeholder="Search queries...")
            
            # Filter queries if search term provided
            if search_term:
                display_queries = db.search_queries(search_term, limit=10)
            else:
                display_queries = recent_queries[:5]  # Show last 5 by default
            
            # Show queries
            for idx, hist_item in enumerate(display_queries, 1):
                query_preview = hist_item['query'][:50] + "..." if len(hist_item['query']) > 50 else hist_item['query']
                with st.expander(f"{idx}. {query_preview}", expanded=False):
                    st.markdown(f"**Query:** {hist_item['query']}")
                    st.markdown(f"**Time:** {hist_item['timestamp']}")
                    st.markdown(f"**Iterations:** {hist_item.get('iterations', 'N/A')}")
                    st.markdown(f"**Sources:** {hist_item.get('sources_count', 'N/A')}")
                    st.markdown(f"**Model:** {hist_item.get('model', 'N/A')}")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button(f"🔄 Rerun", key=f"rerun_db_{hist_item['id']}"):
                            st.session_state.rerun_query = hist_item['query']
                            st.rerun()
                    with col2:
                        if st.button(f"🗑️ Delete", key=f"delete_db_{hist_item['id']}"):
                            db.delete_query(hist_item['id'])
                            st.rerun()
            
            # Statistics and clear button
            stats = db.get_statistics()
            with st.expander("📊 History Statistics"):
                st.metric("Total Queries", stats['total_queries'])
                st.metric("Avg Iterations", stats['avg_iterations'])
                st.metric("Avg Sources", stats['avg_sources'])
            
            if st.button("🗑️ Clear All History", use_container_width=True):
                db.clear_all()
                st.rerun()
        else:
            st.info("No queries yet. Start researching!")
        
        st.divider()
        
        st.markdown("### 📊 About")
        st.info(
            "This agent uses LangGraph to orchestrate:\n"
            "- **Web Search**: Tavily API\n"
            "- **Analysis**: Google Gemini\n"
            "- **Iteration**: Intelligent decision-making\n\n"
            "**New in Phase 5:**\n"
            "- 📄 PDF Export\n"
            "- 💾 Persistent History\n"
            "- 🔍 Search History\n"
            "- 📊 Analytics"
        )
    
    # Main content area
    st.header("💭 Ask Your Research Question")
    
    # Check if we need to rerun a query from history or use a suggested query
    default_query = ""
    if 'rerun_query' in st.session_state:
        default_query = st.session_state.rerun_query
        del st.session_state.rerun_query
    elif 'suggested_query' in st.session_state:
        default_query = st.session_state.suggested_query
        del st.session_state.suggested_query
    
    # Query input
    user_query = st.text_area(
        "Enter your research question:",
        value=default_query,
        placeholder="e.g., What are the latest developments in quantum computing?",
        height=100,
        help="Ask any question that requires web research"
    )
    
    # Example queries
    with st.expander("📝 Example Queries"):
        st.markdown(
            """
            - What are the latest breakthroughs in AI research in 2024?
            - How does climate change affect ocean biodiversity?
            - What are the best practices for building scalable microservices?
            - Compare the economic policies of different countries on renewable energy
            - What are the recent discoveries about black holes?
            """
        )
    
    # Research button
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        research_button = st.button(
            "🚀 Start Research",
            type="primary",
            use_container_width=True,
            disabled=not user_query
        )
    
    # Results area
    if research_button and user_query:
        st.divider()
        st.header("🔬 Research Results")
        
        # Create agent
        try:
            agent = create_agent(provider=ai_provider)
            
            # Create progress containers
            progress_container = st.container()
            results_container = st.container()
            
            # Streaming real-time updates
            if enable_streaming:
                logger.info("=" * 80)
                logger.info("STREAMING MODE ENABLED")
                logger.info(f"Query: {user_query}")
                logger.info(f"Max Iterations: {max_iterations}")
                logger.info("=" * 80)
                
                with progress_container:
                    st.info("🌊 Streaming mode enabled - You'll see updates as each iteration completes")
                    
                    # Add progress bar
                    progress_bar = st.progress(0)
                    progress_text = st.empty()
                    
                    # Create placeholder containers for each iteration
                    iteration_placeholders = []
                    for i in range(max_iterations):
                        iteration_placeholders.append(st.empty())
                    
                    status = st.status("🔄 Research in progress...", expanded=True)
                    
                    with status:
                        st.write(f"**Query:** {user_query}")
                        st.write(f"**Max Iterations:** {max_iterations}")
                        st.write(f"**Model:** {model_name}")
                        st.write("")
                        st.write("🔍 Initializing research agent...")
                        
                        # Run research with manual state tracking for streaming
                        from src.core.state import create_initial_state
                        current_state = create_initial_state(user_query, max_iterations)
                        logger.info(f"Initial state created. Keys: {current_state.keys()}")
                        
                        # Import nodes directly for streaming
                        from src.nodes.search_node import web_search_node
                        from src.nodes.analysis_node import AnalysisNode
                        from src.nodes.decision_node import decision_node, should_continue
                        
                        # Create analysis node with selected provider
                        analysis_node_instance = AnalysisNode(provider=ai_provider)
                        
                        iteration_count = 0
                        should_continue_flag = True
                        
                        while should_continue_flag and iteration_count < max_iterations:
                            iteration_count += 1
                            logger.info(f"\n{'='*60}")
                            logger.info(f"STARTING ITERATION {iteration_count}")
                            logger.info(f"{'='*60}")
                            
                            # Update progress bar
                            progress = iteration_count / max_iterations
                            progress_bar.progress(progress)
                            progress_text.text(f"Progress: Iteration {iteration_count}/{max_iterations} ({int(progress * 100)}%)")
                            
                            st.write(f"**Iteration {iteration_count}:** Starting...")
                            
                            # Search
                            st.write(f"  🔍 Searching...")
                            logger.info("Calling web_search_node...")
                            current_state = web_search_node(current_state)
                            logger.info(f"Search complete. Total sources: {len(current_state.get('sources', []))}")
                            search_query = current_state['search_queries'][-1] if current_state.get('search_queries') else "N/A"
                            st.write(f"  ✅ Search complete - Query: `{search_query}`")
                            
                            # Analyze
                            st.write(f"  🤖 Analyzing with {ai_provider.title()}...")
                            logger.info("Calling analysis_node_instance...")
                            logger.info(f"Analysis BEFORE: {len(current_state.get('analysis', ''))}")
                            current_state = analysis_node_instance(current_state)
                            logger.info(f"Analysis AFTER: {len(current_state.get('analysis', ''))}")
                            logger.info(f"Iteration analyses count: {len(current_state.get('iteration_analyses', []))}")
                            st.write(f"  ✅ Analysis complete")
                            
                            # Update iteration placeholder
                            if iteration_count <= len(iteration_placeholders):
                                with iteration_placeholders[iteration_count - 1].container():
                                    with st.expander(f"**Iteration {iteration_count}** - Live Update", expanded=True):
                                        st.markdown(f"**🔍 Search Query:** `{search_query}`")
                                        st.markdown(f"**📊 Sources Found:** {len(current_state.get('search_results', []))}")
                                        if current_state.get('iteration_analyses') and len(current_state['iteration_analyses']) >= iteration_count:
                                            st.markdown("---")
                                            st.markdown(current_state['iteration_analyses'][-1])
                            
                            # Decide
                            st.write(f"  🤔 Evaluating completeness...")
                            logger.info("Calling decision_node...")
                            current_state = decision_node(current_state)
                            decision = should_continue(current_state)
                            logger.info(f"Decision: {decision}")
                            should_continue_flag = (decision == "continue")
                            
                            if should_continue_flag:
                                st.write(f"  🔄 Continuing to next iteration...")
                                logger.info("Continuing to next iteration")
                            else:
                                st.write(f"  🎯 Research complete!")
                                logger.info("Research deemed complete")
                        
                        final_state = current_state
                        logger.info(f"\n{'='*60}")
                        logger.info("ALL ITERATIONS COMPLETE")
                        logger.info(f"Final state keys: {final_state.keys()}")
                        logger.info(f"Final analysis length: {len(final_state.get('analysis', ''))}")
                        logger.info(f"Final analysis preview: {final_state.get('analysis', '')[:200]}...")
                        logger.info(f"Iteration analyses count: {len(final_state.get('iteration_analyses', []))}")
                        logger.info(f"{'='*60}\n")
                        st.write("✅ All iterations completed!")
                        status.update(label="✅ Research Complete", state="complete")
            
            # Standard non-streaming mode
            else:
                logger.info("=" * 80)
                logger.info("STANDARD MODE (Non-streaming)")
                logger.info(f"Query: {user_query}")
                logger.info(f"Max Iterations: {max_iterations}")
                logger.info("=" * 80)
                
                with progress_container:
                    # Add progress indicator
                    progress_bar = st.progress(0)
                    progress_text = st.empty()
                    progress_text.text("Initializing research agent...")
                    
                    status = st.status("🔄 Research in progress...", expanded=True)
                    
                    with status:
                        st.write(f"**Query:** {user_query}")
                        st.write(f"**Max Iterations:** {max_iterations}")
                        st.write(f"**Model:** {model_name}")
                        st.write("")
                        
                        # Run research
                        st.write("🔍 Initializing research agent...")
                        logger.info("Calling agent.research()...")
                        
                        # Update progress to show research started
                        progress_bar.progress(0.2)
                        progress_text.text("Running research iterations...")
                        
                        final_state = agent.research(
                            query=user_query,
                            max_iterations=max_iterations
                        )
                        
                        # Update progress after research
                        progress_bar.progress(0.9)
                        progress_text.text("Finalizing results...")
                        
                        logger.info(f"Research complete. Final state keys: {final_state.keys()}")
                        logger.info(f"Final analysis length: {len(final_state.get('analysis', ''))}")
                        logger.info(f"Final analysis preview: {final_state.get('analysis', '')[:200]}...")
                        
                        st.write("✅ Research completed!")
                        progress_bar.progress(1.0)
                        progress_text.text("✅ Complete!")
                        status.update(label="✅ Research Complete", state="complete")
            
            # Save to persistent database
            db = get_db()
            db.save_query(user_query, final_state, model_name, ai_provider)
            logger.info(f"Query saved to persistent database (provider: {ai_provider}, model: {model_name})")
            
            # Display results
            with results_container:
                # Show iteration-by-iteration results
                st.subheader("� Research Iterations")
                
                iteration_analyses = final_state.get('iteration_analyses', [])
                total_iterations = final_state.get('current_iteration', 0)
                
                if iteration_analyses:
                    for idx, iter_analysis in enumerate(iteration_analyses, 1):
                        # Determine which sources belong to this iteration
                        all_sources = final_state.get('sources', [])
                        search_queries = final_state.get('search_queries', [])
                        
                        # Get the search query for this iteration
                        iter_query = search_queries[idx - 1] if idx <= len(search_queries) else "N/A"
                        
                        with st.expander(f"**Iteration {idx}** - {len(iter_analysis)} characters analyzed", expanded=(idx == total_iterations)):
                            st.markdown(f"**🔍 Search Query:** `{iter_query}`")
                            st.markdown("---")
                            st.markdown(iter_analysis)
                else:
                    st.info("No iteration data available.")
                
                # Display final comprehensive analysis
                st.subheader("�📊 Final Analysis")
                
                if final_state.get('analysis'):
                    st.markdown(final_state['analysis'])
                else:
                    st.warning("No analysis generated.")
                
                # Display sources
                st.subheader("📚 All Sources")
                if final_state.get('sources'):
                    sources_md = format_sources(final_state['sources'])
                    st.markdown(sources_md)
                else:
                    st.info("No sources found.")
                
                # Display metadata in expander
                with st.expander("🔍 Research Metadata"):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.metric("Iterations", final_state.get('current_iteration', 0))
                        st.metric("Sources Found", final_state.get('total_sources_found', 0))
                    
                    with col2:
                        st.metric("Search Queries", len(final_state.get('search_queries', [])))
                        st.metric("Unique Sources", len(final_state.get('sources', [])))
                    
                    with col3:
                        started = final_state.get('started_at', 'N/A')
                        completed = final_state.get('completed_at', 'N/A')
                        if started != 'N/A' and completed != 'N/A' and started and completed:
                            try:
                                start_dt = datetime.fromisoformat(started)
                                end_dt = datetime.fromisoformat(completed)
                                duration = (end_dt - start_dt).total_seconds()
                                st.metric("Duration", f"{duration:.1f}s")
                            except (ValueError, TypeError):
                                st.metric("Duration", "N/A")
                        else:
                            st.metric("Duration", "N/A")
                    
                    # Show search queries
                    if final_state.get('search_queries'):
                        st.write("**Search Queries Used:**")
                        for idx, query in enumerate(final_state['search_queries'], 1):
                            st.write(f"{idx}. {query}")
                    
                    # Show errors if any
                    if final_state.get('errors'):
                        st.write("**Errors:**")
                        for error in final_state['errors']:
                            st.error(error)
                
                # Export functionality
                st.subheader("💾 Export Results")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    # Export as Markdown
                    markdown_content = generate_markdown_export(final_state, user_query)
                    st.download_button(
                        label="📥 Download as Markdown",
                        data=markdown_content,
                        file_name=f"research_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                        mime="text/markdown"
                    )
                
                with col2:
                    # Export as Text
                    text_content = generate_text_export(final_state, user_query)
                    st.download_button(
                        label="📥 Download as Text",
                        data=text_content,
                        file_name=f"research_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                        mime="text/plain"
                    )
                
                with col3:
                    # Export as PDF (NEW!)
                    pdf_buffer = generate_pdf_export(final_state, user_query)
                    st.download_button(
                        label="📄 Download as PDF",
                        data=pdf_buffer,
                        file_name=f"research_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                        mime="application/pdf"
                    )
                
                # Query Suggestions (NEW!)
                st.subheader("💡 Suggested Follow-up Questions")
                with st.spinner("Generating suggestions..."):
                    suggestions = generate_query_suggestions(
                        final_state.get('analysis', ''),
                        user_query,
                        model_name
                    )
                
                if suggestions:
                    st.info("Click on any question below to start a new research session:")
                    for idx, suggestion in enumerate(suggestions, 1):
                        if st.button(f"🔍 {suggestion}", key=f"suggestion_{idx}"):
                            st.session_state.suggested_query = suggestion
                            st.rerun()
                else:
                    st.info("Could not generate suggestions at this time.")
        
        except Exception as e:
            st.error(f"❌ Research failed: {str(e)}")
            import traceback
            with st.expander("Error Details"):
                st.code(traceback.format_exc())


if __name__ == "__main__":
    main()
