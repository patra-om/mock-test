"""
Feedback Agent - Generates detailed performance feedback and study plans
"""

import json
import logging
from typing import Dict, List, Any
from datetime import datetime, timedelta
from langchain_core.prompts import PromptTemplate
from app.config import Config

logger = logging.getLogger(__name__)

class FeedbackAgent:
    """Agent responsible for generating performance feedback and improvement plans"""
    
    def __init__(self, llm):
        self.llm = llm
        self.prompt_template = PromptTemplate.from_template(
            Config.AGENT_PROMPTS['feedback_agent']
        )
    
    def generate_feedback(self, exam: Dict[str, Any], answers: Dict[str, str], 
                         time_taken: Dict[str, int]) -> Dict[str, Any]:
        """Generate comprehensive feedback and improvement plans"""
        try:
            # Calculate basic performance metrics
            performance = self._calculate_performance(exam, answers, time_taken)
            
            # Generate AI-powered insights
            ai_insights = self._generate_ai_insights(exam, answers, time_taken, performance)
            
            # Create study plans
            fast_track_plan = self._create_fast_track_plan(performance, exam)
            deep_mastery_plan = self._create_deep_mastery_plan(performance, exam)
            
            # Compile comprehensive feedback
            feedback = {
                'performance_summary': performance,
                'ai_insights': ai_insights,
                'topic_analysis': self._analyze_topics(exam, answers, performance),
                'time_analysis': self._analyze_time_management(exam, answers, time_taken),
                'improvement_areas': self._identify_improvement_areas(performance),
                'strengths': self._identify_strengths(performance),
                'study_plans': {
                    'fast_track': fast_track_plan,
                    'deep_mastery': deep_mastery_plan
                },
                'next_steps': self._generate_next_steps(performance),
                'generated_at': datetime.utcnow().isoformat()
            }
            
            return {
                'feedback': feedback,
                'performance': performance
            }
            
        except Exception as e:
            logger.error(f"Error generating feedback: {e}")
            return self._generate_fallback_feedback(exam, answers, time_taken)
    
    def _calculate_performance(self, exam: Dict[str, Any], answers: Dict[str, str], 
                             time_taken: Dict[str, int]) -> Dict[str, Any]:
        """Calculate detailed performance metrics"""
        questions = exam.get('questions', {})
        total_questions = len(questions)
        
        # Score calculation
        correct = 0
        incorrect = 0
        unattempted = 0
        total_marks = 0
        marks_obtained = 0
        
        # Topic-wise performance
        topic_performance = {}
        subject_performance = {}
        difficulty_performance = {'easy': {'correct': 0, 'total': 0}, 
                                'medium': {'correct': 0, 'total': 0},
                                'hard': {'correct': 0, 'total': 0}}
        
        for q_id, question in questions.items():
            total_marks += question.get('marks', 4)
            
            # Get student answer
            student_answer = answers.get(q_id)
            correct_answer = question.get('correct_answer')
            
            # Topic tracking
            topic = question.get('topic', 'Unknown')
            subject = question.get('subject', 'Unknown')
            difficulty = question.get('difficulty', 'medium')
            
            if topic not in topic_performance:
                topic_performance[topic] = {'correct': 0, 'total': 0, 'time_spent': 0}
            if subject not in subject_performance:
                subject_performance[subject] = {'correct': 0, 'total': 0, 'time_spent': 0}
            
            topic_performance[topic]['total'] += 1
            subject_performance[subject]['total'] += 1
            difficulty_performance[difficulty]['total'] += 1
            
            # Add time spent
            q_time = time_taken.get(q_id, 0)
            topic_performance[topic]['time_spent'] += q_time
            subject_performance[subject]['time_spent'] += q_time
            
            if student_answer:
                if student_answer == correct_answer:
                    correct += 1
                    marks_obtained += question.get('marks', 4)
                    topic_performance[topic]['correct'] += 1
                    subject_performance[subject]['correct'] += 1
                    difficulty_performance[difficulty]['correct'] += 1
                else:
                    incorrect += 1
                    if exam.get('negative_marking', False):
                        marks_obtained += question.get('negative_marks', -1)
            else:
                unattempted += 1
        
        # Calculate percentages
        accuracy = (correct / total_questions * 100) if total_questions > 0 else 0
        attempt_rate = ((correct + incorrect) / total_questions * 100) if total_questions > 0 else 0
        score_percentage = (marks_obtained / total_marks * 100) if total_marks > 0 else 0
        
        # Calculate topic percentages
        for topic in topic_performance:
            total = topic_performance[topic]['total']
            if total > 0:
                topic_performance[topic]['accuracy'] = (topic_performance[topic]['correct'] / total) * 100
                topic_performance[topic]['avg_time'] = topic_performance[topic]['time_spent'] / total
        
        # Calculate subject percentages
        for subject in subject_performance:
            total = subject_performance[subject]['total']
            if total > 0:
                subject_performance[subject]['accuracy'] = (subject_performance[subject]['correct'] / total) * 100
                subject_performance[subject]['avg_time'] = subject_performance[subject]['time_spent'] / total
        
        # Calculate difficulty percentages
        for difficulty in difficulty_performance:
            total = difficulty_performance[difficulty]['total']
            if total > 0:
                difficulty_performance[difficulty]['accuracy'] = (difficulty_performance[difficulty]['correct'] / total) * 100
        
        return {
            'overall': {
                'total_questions': total_questions,
                'correct': correct,
                'incorrect': incorrect,
                'unattempted': unattempted,
                'accuracy': round(accuracy, 2),
                'attempt_rate': round(attempt_rate, 2),
                'score_percentage': round(score_percentage, 2),
                'total_marks': total_marks,
                'marks_obtained': marks_obtained
            },
            'topic_wise': topic_performance,
            'subject_wise': subject_performance,
            'difficulty_wise': difficulty_performance,
            'total_time_spent': sum(time_taken.values())
        }
    
    def _generate_ai_insights(self, exam: Dict[str, Any], answers: Dict[str, str], 
                            time_taken: Dict[str, int], performance: Dict[str, Any]) -> str:
        """Generate AI-powered insights using LLM"""
        try:
            # Create context for LLM
            prompt = self.prompt_template.format(
                exam=json.dumps({
                    'exam_type': exam.get('exam_type'),
                    'total_questions': exam.get('total_questions'),
                    'sections': list(exam.get('sections', {}).keys())
                }, indent=2),
                answers=f"Attempted: {len([a for a in answers.values() if a])}/{len(answers)}",
                time_taken=f"Total time: {sum(time_taken.values())} seconds",
                performance=json.dumps(performance['overall'], indent=2)
            )
            
            # Get LLM response
            response = self.llm.invoke(prompt)
            return response
            
        except Exception as e:
            logger.error(f"Error generating AI insights: {e}")
            return self._generate_fallback_insights(performance)
    
    def _generate_fallback_insights(self, performance: Dict[str, Any]) -> str:
        """Generate fallback insights when LLM fails"""
        overall = performance['overall']
        accuracy = overall['accuracy']
        attempt_rate = overall['attempt_rate']
        
        insights = []
        
        if accuracy >= 80:
            insights.append("Excellent performance! You have a strong grasp of the concepts.")
        elif accuracy >= 60:
            insights.append("Good performance with room for improvement in accuracy.")
        else:
            insights.append("Focus needed on conceptual understanding and practice.")
        
        if attempt_rate < 80:
            insights.append("Work on time management - many questions were left unattempted.")
        
        if overall['incorrect'] > overall['unattempted']:
            insights.append("Review answer selection strategy - too many incorrect attempts.")
        
        return " ".join(insights)
    
    def _analyze_topics(self, exam: Dict[str, Any], answers: Dict[str, str], 
                       performance: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Analyze topic-wise performance"""
        topic_analysis = []
        
        for topic, stats in performance['topic_wise'].items():
            analysis = {
                'topic': topic,
                'accuracy': round(stats['accuracy'], 2),
                'questions_attempted': stats['correct'] + (stats['total'] - stats['correct']),
                'questions_correct': stats['correct'],
                'total_questions': stats['total'],
                'avg_time_per_question': round(stats.get('avg_time', 0), 2),
                'performance_level': self._get_performance_level(stats['accuracy']),
                'priority': self._get_topic_priority(stats)
            }
            topic_analysis.append(analysis)
        
        # Sort by priority (lowest accuracy first)
        topic_analysis.sort(key=lambda x: x['accuracy'])
        
        return topic_analysis
    
    def _analyze_time_management(self, exam: Dict[str, Any], answers: Dict[str, str], 
                               time_taken: Dict[str, int]) -> Dict[str, Any]:
        """Analyze time management performance"""
        total_time = sum(time_taken.values())
        total_duration = exam.get('duration', 180) * 60  # Convert to seconds
        questions = exam.get('questions', {})
        
        # Calculate average time per question
        attempted_questions = len([a for a in answers.values() if a])
        avg_time_per_question = total_time / attempted_questions if attempted_questions > 0 else 0
        
        # Recommended time per question
        total_questions = len(questions)
        recommended_time_per_question = total_duration / total_questions if total_questions > 0 else 0
        
        # Time efficiency
        time_efficiency = (recommended_time_per_question / avg_time_per_question * 100) if avg_time_per_question > 0 else 0
        
        return {
            'total_time_spent': total_time,
            'total_available_time': total_duration,
            'time_utilization': round((total_time / total_duration * 100), 2),
            'avg_time_per_question': round(avg_time_per_question, 2),
            'recommended_time_per_question': round(recommended_time_per_question, 2),
            'time_efficiency': round(time_efficiency, 2),
            'time_management_rating': self._get_time_management_rating(time_efficiency)
        }
    
    def _identify_improvement_areas(self, performance: Dict[str, Any]) -> List[str]:
        """Identify key areas for improvement"""
        areas = []
        overall = performance['overall']
        
        if overall['accuracy'] < 70:
            areas.append("Concept clarity and understanding")
        
        if overall['attempt_rate'] < 80:
            areas.append("Time management and speed")
        
        if overall['incorrect'] > overall['correct']:
            areas.append("Answer selection strategy")
        
        # Find weakest topics
        weak_topics = [
            topic for topic, stats in performance['topic_wise'].items() 
            if stats.get('accuracy', 0) < 50
        ]
        
        if weak_topics:
            areas.append(f"Focus on weak topics: {', '.join(weak_topics[:3])}")
        
        return areas
    
    def _identify_strengths(self, performance: Dict[str, Any]) -> List[str]:
        """Identify strengths from performance"""
        strengths = []
        overall = performance['overall']
        
        if overall['accuracy'] >= 80:
            strengths.append("Excellent conceptual understanding")
        
        if overall['attempt_rate'] >= 90:
            strengths.append("Good time management")
        
        # Find strong topics
        strong_topics = [
            topic for topic, stats in performance['topic_wise'].items() 
            if stats.get('accuracy', 0) >= 80
        ]
        
        if strong_topics:
            strengths.append(f"Strong performance in: {', '.join(strong_topics[:3])}")
        
        return strengths
    
    def _create_fast_track_plan(self, performance: Dict[str, Any], exam: Dict[str, Any]) -> Dict[str, Any]:
        """Create a fast track improvement plan (2-4 weeks)"""
        weak_topics = [
            topic for topic, stats in performance['topic_wise'].items() 
            if stats.get('accuracy', 0) < 60
        ]
        
        plan = {
            'duration': '2-4 weeks',
            'focus': 'Quick wins and immediate improvements',
            'daily_hours': 2,
            'total_estimated_hours': 40,
            'weeks': []
        }
        
        # Week 1-2: Address weakest topics
        plan['weeks'].extend([
            {
                'week': 1,
                'focus': 'Foundation strengthening',
                'topics': weak_topics[:3],
                'activities': [
                    'Review basic concepts',
                    'Practice 20 questions daily',
                    'Analyze mistakes'
                ],
                'hours_per_day': 2
            },
            {
                'week': 2,
                'focus': 'Practice and speed',
                'topics': weak_topics[:3],
                'activities': [
                    'Timed practice sessions',
                    'Mock tests (mini)',
                    'Time management drills'
                ],
                'hours_per_day': 2
            }
        ])
        
        # Week 3-4: Consolidation
        if len(weak_topics) > 3:
            plan['weeks'].extend([
                {
                    'week': 3,
                    'focus': 'Expand coverage',
                    'topics': weak_topics[3:6],
                    'activities': [
                        'Concept revision',
                        'Mixed practice',
                        'Error analysis'
                    ],
                    'hours_per_day': 2
                },
                {
                    'week': 4,
                    'focus': 'Final preparation',
                    'topics': 'All covered topics',
                    'activities': [
                        'Full mock tests',
                        'Revision of mistakes',
                        'Strategy refinement'
                    ],
                    'hours_per_day': 2
                }
            ])
        
        return plan
    
    def _create_deep_mastery_plan(self, performance: Dict[str, Any], exam: Dict[str, Any]) -> Dict[str, Any]:
        """Create a comprehensive deep mastery plan (8-12 weeks)"""
        all_topics = list(performance['topic_wise'].keys())
        
        plan = {
            'duration': '8-12 weeks',
            'focus': 'Comprehensive mastery and excellence',
            'daily_hours': 3,
            'total_estimated_hours': 200,
            'phases': []
        }
        
        # Phase 1: Foundation (Weeks 1-3)
        plan['phases'].append({
            'phase': 1,
            'name': 'Foundation Building',
            'weeks': '1-3',
            'focus': 'Strengthen conceptual understanding',
            'topics': all_topics,
            'activities': [
                'Systematic concept study',
                'Fundamental problem solving',
                'Build strong base knowledge'
            ],
            'weekly_hours': 21
        })
        
        # Phase 2: Skill Development (Weeks 4-6)
        plan['phases'].append({
            'phase': 2,
            'name': 'Skill Development',
            'weeks': '4-6',
            'focus': 'Develop problem-solving skills',
            'topics': all_topics,
            'activities': [
                'Advanced problem solving',
                'Application-based questions',
                'Pattern recognition'
            ],
            'weekly_hours': 21
        })
        
        # Phase 3: Mastery (Weeks 7-9)
        plan['phases'].append({
            'phase': 3,
            'name': 'Mastery Achievement',
            'weeks': '7-9',
            'focus': 'Achieve topic mastery',
            'topics': all_topics,
            'activities': [
                'Complex problem solving',
                'Integration across topics',
                'Speed and accuracy'
            ],
            'weekly_hours': 21
        })
        
        # Phase 4: Excellence (Weeks 10-12)
        plan['phases'].append({
            'phase': 4,
            'name': 'Excellence & Strategy',
            'weeks': '10-12',
            'focus': 'Exam strategy and peak performance',
            'topics': 'Strategy and revision',
            'activities': [
                'Full-length mock tests',
                'Strategy optimization',
                'Final revision and fine-tuning'
            ],
            'weekly_hours': 21
        })
        
        return plan
    
    def _generate_next_steps(self, performance: Dict[str, Any]) -> List[str]:
        """Generate immediate next steps"""
        steps = []
        overall = performance['overall']
        
        if overall['accuracy'] < 50:
            steps.append("Start with basic concept revision using textbooks")
            steps.append("Practice 10-15 easy questions daily")
        elif overall['accuracy'] < 70:
            steps.append("Focus on moderate difficulty questions")
            steps.append("Take topic-wise tests")
        else:
            steps.append("Take full-length mock tests")
            steps.append("Work on time management strategies")
        
        # Add specific topic recommendations
        weak_topics = [
            topic for topic, stats in performance['topic_wise'].items() 
            if stats.get('accuracy', 0) < 60
        ]
        
        if weak_topics:
            steps.append(f"Prioritize studying: {', '.join(weak_topics[:2])}")
        
        return steps
    
    def _get_performance_level(self, accuracy: float) -> str:
        """Get performance level based on accuracy"""
        if accuracy >= 80:
            return 'Excellent'
        elif accuracy >= 60:
            return 'Good'
        elif accuracy >= 40:
            return 'Average'
        else:
            return 'Needs Improvement'
    
    def _get_topic_priority(self, stats: Dict[str, Any]) -> str:
        """Get topic priority based on performance"""
        accuracy = stats.get('accuracy', 0)
        total = stats.get('total', 0)
        
        if accuracy < 40:
            return 'High'
        elif accuracy < 60:
            return 'Medium'
        else:
            return 'Low'
    
    def _get_time_management_rating(self, efficiency: float) -> str:
        """Get time management rating"""
        if efficiency >= 90:
            return 'Excellent'
        elif efficiency >= 70:
            return 'Good'
        elif efficiency >= 50:
            return 'Average'
        else:
            return 'Needs Improvement'
    
    def _generate_fallback_feedback(self, exam: Dict[str, Any], answers: Dict[str, str], 
                                  time_taken: Dict[str, int]) -> Dict[str, Any]:
        """Generate basic feedback when AI generation fails"""
        performance = self._calculate_performance(exam, answers, time_taken)
        
        feedback = {
            'performance_summary': performance,
            'ai_insights': 'Basic performance analysis completed.',
            'topic_analysis': self._analyze_topics(exam, answers, performance),
            'time_analysis': self._analyze_time_management(exam, answers, time_taken),
            'improvement_areas': self._identify_improvement_areas(performance),
            'strengths': self._identify_strengths(performance),
            'study_plans': {
                'fast_track': {'message': 'Focus on weak areas for 2-4 weeks'},
                'deep_mastery': {'message': 'Comprehensive 8-12 week program recommended'}
            },
            'next_steps': self._generate_next_steps(performance),
            'generated_at': datetime.utcnow().isoformat()
        }
        
        return {
            'feedback': feedback,
            'performance': performance
        }