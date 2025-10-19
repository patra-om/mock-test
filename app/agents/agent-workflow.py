"""
Pymock Agents Workflow using LangGraph
Multi-agent system for exam generation and feedback
"""

import json
import logging
from datetime import datetime
from typing import Dict, List, Any, TypedDict
from langchain_core.messages import HumanMessage, AIMessage
from langchain_community.llms import Ollama
from langgraph.graph import StateGraph, END
from langchain_core.prompts import PromptTemplate

from app.config import Config
from agents.syllabus_agent import SyllabusAgent
from agents.paper_agent import PaperAgent  
from agents.mock_agent import MockAgent
from agents.feedback_agent import FeedbackAgent

logger = logging.getLogger(__name__)

class ExamState(TypedDict):
    """State for exam workflow"""
    exam_type: str
    subject_areas: List[str]
    difficulty: str
    duration: int
    num_questions: int
    negative_marking: bool
    
    # Workflow state
    syllabus_info: Dict[str, Any]
    questions: List[Dict[str, Any]]
    exam: Dict[str, Any]
    
    # For submissions
    answers: Dict[str, str]
    time_taken: Dict[str, int]
    feedback: Dict[str, Any]
    performance: Dict[str, Any]
    
    # Chat integration
    chat_message: str
    user_id: str
    intent: str
    exam_params: Dict[str, Any]
    response: str
    
    # Control flow
    generate_feedback: bool
    parse_intent: bool
    
    # Metadata
    generation_time: float
    errors: List[str]

def create_exam_workflow() -> StateGraph:
    """Create the main exam workflow using LangGraph"""
    
    # Initialize Ollama LLM
    llm = Ollama(
        base_url=Config.OLLAMA_BASE_URL,
        model=Config.MODEL_NAME,
        temperature=0.7
    )
    
    # Initialize agents
    syllabus_agent = SyllabusAgent(llm)
    paper_agent = PaperAgent(llm)
    mock_agent = MockAgent()
    feedback_agent = FeedbackAgent(llm)
    
    def router_node(state: ExamState) -> ExamState:
        """Route to appropriate workflow based on input"""
        logger.info("Router: Determining workflow path")
        
        if state.get('parse_intent'):
            return {'next': 'chat_parser'}
        elif state.get('generate_feedback'):
            return {'next': 'feedback_generator'}
        else:
            return {'next': 'syllabus_analyzer'}
    
    def chat_parser_node(state: ExamState) -> ExamState:
        """Parse natural language chat input"""
        logger.info("Chat Parser: Processing natural language input")
        
        try:
            message = state['chat_message']
            
            # Simple intent recognition (can be enhanced with more sophisticated NLP)
            intent = 'unknown'
            exam_params = {}
            response = "I didn't understand your request."
            
            message_lower = message.lower()
            
            # Check for exam generation intent
            if any(keyword in message_lower for keyword in ['mock', 'test', 'exam', 'practice']):
                intent = 'generate_exam'
                
                # Extract exam type
                for exam_type in Config.EXAM_TYPES.keys():
                    if exam_type.lower() in message_lower or exam_type.replace('_', ' ').lower() in message_lower:
                        exam_params['exam_type'] = exam_type
                        break
                else:
                    exam_params['exam_type'] = 'JEE_MAIN'  # Default
                
                # Extract difficulty
                if 'easy' in message_lower:
                    exam_params['difficulty'] = 'easy'
                elif 'hard' in message_lower or 'difficult' in message_lower:
                    exam_params['difficulty'] = 'hard'
                else:
                    exam_params['difficulty'] = 'medium'
                
                # Set default parameters
                exam_config = Config.EXAM_TYPES[exam_params['exam_type']]
                exam_params.update({
                    'subject_areas': exam_config['subjects'],
                    'duration': exam_config['duration'],
                    'num_questions': exam_config['total_questions'],
                    'negative_marking': exam_config['negative_marking']
                })
                
                response = f"I'll generate a {exam_params['difficulty']} {exam_params['exam_type']} mock exam for you."
            
            return {
                **state,
                'intent': intent,
                'exam_params': exam_params,
                'response': response
            }
            
        except Exception as e:
            logger.error(f"Chat Parser error: {e}")
            return {
                **state,
                'intent': 'error',
                'response': "Sorry, I encountered an error processing your request.",
                'errors': state.get('errors', []) + [str(e)]
            }
    
    def syllabus_analyzer_node(state: ExamState) -> ExamState:
        """Analyze syllabus and get topic weights"""
        logger.info(f"Syllabus Agent: Analyzing {state['exam_type']} syllabus")
        
        start_time = datetime.utcnow()
        
        try:
            syllabus_info = syllabus_agent.analyze_syllabus(
                exam_type=state['exam_type'],
                subject_areas=state['subject_areas']
            )
            
            logger.info(f"Syllabus analysis completed for {len(syllabus_info.get('topics', []))} topics")
            
            return {
                **state,
                'syllabus_info': syllabus_info
            }
            
        except Exception as e:
            logger.error(f"Syllabus Agent error: {e}")
            return {
                **state,
                'syllabus_info': {},
                'errors': state.get('errors', []) + [str(e)]
            }
    
    def paper_generator_node(state: ExamState) -> ExamState:
        """Generate exam questions"""
        logger.info(f"Paper Agent: Generating {state['num_questions']} questions")
        
        try:
            questions = paper_agent.generate_questions(
                syllabus_info=state['syllabus_info'],
                num_questions=state['num_questions'],
                difficulty=state['difficulty'],
                subject_areas=state['subject_areas']
            )
            
            logger.info(f"Generated {len(questions)} questions")
            
            return {
                **state,
                'questions': questions
            }
            
        except Exception as e:
            logger.error(f"Paper Agent error: {e}")
            return {
                **state,
                'questions': [],
                'errors': state.get('errors', []) + [str(e)]
            }
    
    def mock_assembler_node(state: ExamState) -> ExamState:
        """Assemble complete mock exam"""
        logger.info("Mock Agent: Assembling exam")
        
        try:
            exam = mock_agent.assemble_exam(
                exam_type=state['exam_type'],
                questions=state['questions'],
                duration=state['duration'],
                negative_marking=state['negative_marking'],
                subject_areas=state['subject_areas']
            )
            
            generation_time = (datetime.utcnow() - datetime.utcnow()).total_seconds()
            
            return {
                **state,
                'exam': exam,
                'generation_time': generation_time
            }
            
        except Exception as e:
            logger.error(f"Mock Agent error: {e}")
            return {
                **state,
                'exam': {},
                'errors': state.get('errors', []) + [str(e)]
            }
    
    def feedback_generator_node(state: ExamState) -> ExamState:
        """Generate detailed feedback and improvement plans"""
        logger.info("Feedback Agent: Generating feedback")
        
        try:
            feedback_result = feedback_agent.generate_feedback(
                exam=state['exam'],
                answers=state['answers'],
                time_taken=state.get('time_taken', {})
            )
            
            return {
                **state,
                'feedback': feedback_result['feedback'],
                'performance': feedback_result['performance']
            }
            
        except Exception as e:
            logger.error(f"Feedback Agent error: {e}")
            return {
                **state,
                'feedback': {},
                'performance': {},
                'errors': state.get('errors', []) + [str(e)]
            }
    
    # Create workflow graph
    workflow = StateGraph(ExamState)
    
    # Add nodes
    workflow.add_node("router", router_node)
    workflow.add_node("chat_parser", chat_parser_node)
    workflow.add_node("syllabus_analyzer", syllabus_analyzer_node)
    workflow.add_node("paper_generator", paper_generator_node)
    workflow.add_node("mock_assembler", mock_assembler_node)
    workflow.add_node("feedback_generator", feedback_generator_node)
    
    # Define entry point
    workflow.set_entry_point("router")
    
    # Add conditional routing from router
    def route_condition(state: ExamState) -> str:
        next_step = state.get('next', 'syllabus_analyzer')
        return next_step
    
    workflow.add_conditional_edges(
        "router",
        route_condition,
        {
            "chat_parser": "chat_parser",
            "feedback_generator": "feedback_generator", 
            "syllabus_analyzer": "syllabus_analyzer"
        }
    )
    
    # Add edges for exam generation flow
    workflow.add_edge("syllabus_analyzer", "paper_generator")
    workflow.add_edge("paper_generator", "mock_assembler")
    workflow.add_edge("mock_assembler", END)
    
    # Add edges for other flows
    workflow.add_edge("chat_parser", END)
    workflow.add_edge("feedback_generator", END)
    
    # Compile the workflow
    compiled_workflow = workflow.compile()
    
    logger.info("Workflow compiled successfully")
    return compiled_workflow