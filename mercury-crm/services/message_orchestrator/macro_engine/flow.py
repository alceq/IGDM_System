from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass

@dataclass
class Step:
    condition: Optional[str] # Evaluated typically against 'message' or 'sentiment'
    action: str # 'send_macro', 'escalate'
    params: Dict[str, Any] # 'macro_id', 'priority'

@dataclass
class Flow:
    name: str
    trigger: str
    steps: List[Step]

class FlowEngine:
    """
    Executes decision trees to determine actions.
    """
    
    def execute_flow(self, flow: Flow, context: Dict[str, Any]):
        """
        Evaluates steps sequentially. Stops at first match.
        """
        message = context.get('message')
        sentiment = context.get('sentiment', 0.0)
        
        for step in flow.steps:
            if self._evaluate_condition(step.condition, message, sentiment):
                return self._perform_action(step, context)
                
        return None

    def _evaluate_condition(self, condition: Optional[str], message: str, sentiment: float) -> bool:
        if not condition or condition == "default":
            return True
            
        # Extremely basic DSL parser/evaluator
        # Security Note: Use proper safe eval like AST parsing or known operators in prod
        try:
            # Inject locals for eval
            # DANGEROUS IN PROD: eval() is used here for prototyping DSL flexibility.
            # Must strictly sanitize or use a rule engine library.
            safe_locals = {'message': message, 'sentiment': sentiment}
            # Only allow specific simple expressions?
            # For this demo, assuming trustworthy config input.
            return eval(condition, {"__builtins__": {}}, safe_locals)
        except Exception as e:
            print(f"Condition Eval Error: {e}")
            return False

    def _perform_action(self, step: Step, context: Dict[str, Any]):
        return {
            "action": step.action,
            "params": step.params
        }
