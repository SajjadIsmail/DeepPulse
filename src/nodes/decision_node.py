"""
Decision Node
Determines whether to continue searching or end the research process.
"""

from datetime import datetime
from src.core.state import AgentState


class DecisionNode:
    """Node responsible for deciding whether to continue researching."""
    
    def __init__(self):
        """Initialize the decision node."""
        pass
    
    def evaluate_completeness(self, state: AgentState) -> dict:
        """
        Evaluate if the current research is complete enough.
        
        Args:
            state: Current agent state
            
        Returns:
            dict: Evaluation results with score and reasons
        """
        reasons = []
        score = 0
        
        # Check if we have search results
        num_results = len(state['search_results'])
        if num_results >= 10:
            score += 3
            reasons.append(f"✓ Good number of sources ({num_results})")
        elif num_results >= 5:
            score += 2
            reasons.append(f"⚠ Moderate sources ({num_results})")
        else:
            score += 1
            reasons.append(f"⚠ Limited sources ({num_results})")
        
        # Check if we have analysis
        if state['analysis'] and len(state['analysis']) > 500:
            score += 3
            reasons.append("✓ Comprehensive analysis generated")
        elif state['analysis']:
            score += 1
            reasons.append("⚠ Basic analysis generated")
        
        # Check iteration count
        if state['current_iteration'] >= 2:
            score += 2
            reasons.append(f"✓ Multiple iterations completed ({state['current_iteration']})")
        
        # Check for errors
        if state['errors']:
            score -= 1
            reasons.append(f"⚠ Errors encountered: {len(state['errors'])}")
        
        return {
            'score': score,
            'reasons': reasons,
            'is_complete': score >= 6
        }
    
    def should_continue_searching(self, state: AgentState) -> bool:
        """
        Determine if the agent should continue searching.
        
        Args:
            state: Current agent state
            
        Returns:
            bool: True if should continue, False otherwise
        """
        # Check iteration limit
        if state['current_iteration'] >= state['max_iterations']:
            return False
        
        # If first iteration, always continue (unless we have errors)
        if state['current_iteration'] == 0:
            return len(state['errors']) == 0
        
        # Evaluate completeness
        evaluation = self.evaluate_completeness(state)
        
        # Continue if not complete and under iteration limit
        return not evaluation['is_complete']
    
    def __call__(self, state: AgentState) -> AgentState:
        """
        Execute the decision node.
        
        Args:
            state: Current agent state
            
        Returns:
            AgentState: Updated state with decision
        """
        try:
            # Evaluate BEFORE incrementing iteration
            evaluation = self.evaluate_completeness(state)
            should_continue = self.should_continue_searching(state)
            
            # NOW increment iteration counter
            state['current_iteration'] += 1
            
            # Update state
            state['should_continue'] = should_continue
            
            # If ending, mark completion time
            if not should_continue:
                state['completed_at'] = datetime.utcnow().isoformat()
            
            # Log decision
            print(f"\n--- Decision (Iteration {state['current_iteration']}) ---")
            print(f"Completeness Score: {evaluation['score']}")
            for reason in evaluation['reasons']:
                print(f"  {reason}")
            print(f"Continue: {should_continue}")
            print("---\n")
            
            return state
            
        except Exception as e:
            error_msg = f"Decision node error: {str(e)}"
            state['errors'].append(error_msg)
            print(error_msg)
            # On error, stop the process
            state['should_continue'] = False
            state['completed_at'] = datetime.utcnow().isoformat()
            return state


# Convenience function for use in LangGraph
def decision_node(state: AgentState) -> AgentState:
    """
    Decision node function for LangGraph integration.
    
    Args:
        state: Current agent state
        
    Returns:
        AgentState: Updated state
    """
    node = DecisionNode()
    return node(state)


def should_continue(state: AgentState) -> str:
    """
    Router function for LangGraph conditional edges.
    
    Args:
        state: Current agent state
        
    Returns:
        str: "continue" or "end"
    """
    return "continue" if state['should_continue'] else "end"
