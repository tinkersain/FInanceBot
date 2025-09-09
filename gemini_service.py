import google.generativeai as genai
import os
import json
from datetime import datetime
from typing import List, Dict, Any

class GeminiService:
    """Service class for integrating with Google's Gemini AI"""
    
    def __init__(self):
        """Initialize Gemini service with API key"""
        api_key = os.getenv('https://ai.google.dev/gemini-api/docs/api-key?gclsrc=aw.ds&gad_source=1&gad_campaignid=20860602951&gbraid=0AAAAACn9t67fIylHAkeew6V7mT52qEFfz&gclid=Cj0KCQjwwsrFBhD6ARIsAPnUFD3Dws_8jsqsU27MQgtN1DbRvQwI_m-J5nJ-76hsTER2PRZUp3_o0WoaAoV6EALw_wcB#provide-api-key-explicitly')
        if not api_key:
            raise ValueError("https://ai.google.dev/gemini-api/docs/api-key?gclsrc=aw.ds&gad_source=1&gad_campaignid=20860602951&gbraid=0AAAAACn9t67fIylHAkeew6V7mT52qEFfz&gclid=Cj0KCQjwwsrFBhD6ARIsAPnUFD3Dws_8jsqsU27MQgtN1DbRvQwI_m-J5nJ-76hsTER2PRZUp3_o0WoaAoV6EALw_wcB#set-api-env-var")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-pro')
        
        # Common categories for transaction classification
        self.default_categories = [
            'Food & Dining', 'Transportation', 'Shopping', 'Entertainment',
            'Bills & Utilities', 'Healthcare', 'Education', 'Travel',
            'Income', 'Investments', 'Other'
        ]
    
    def categorize_transaction(self, description: str, amount: float, transaction_type: str) -> str:
        """Use Gemini to categorize a transaction"""
        try:
            prompt = f"""
            You are a financial categorization expert. Categorize the following transaction into one of these categories:
            {', '.join(self.default_categories)}
            
            Transaction details:
            - Description: {description}
            - Amount: ${amount}
            - Type: {transaction_type}
            
            Rules:
            1. Return only the category name, nothing else
            2. Choose the most appropriate category from the list
            3. If uncertain, choose "Other"
            4. Consider the description context carefully
            
            Category:
            """
            
            response = self.model.generate_content(prompt)
            category = response.text.strip()
            
            # Validate that the returned category is in our list
            if category in self.default_categories:
                return category
            else:
                return "Other"
                
        except Exception as e:
            print(f"Error categorizing transaction: {e}")
            return "Other"
    
    def generate_insights(self, transaction_data: List[Dict]) -> List[str]:
        """Generate financial insights based on transaction history"""
        try:
            if not transaction_data:
                return ["No recent transactions to analyze."]
            
            # Prepare transaction summary for analysis
            total_income = sum(t['amount'] for t in transaction_data if t['type'] == 'income')
            total_expenses = sum(t['amount'] for t in transaction_data if t['type'] == 'expense')
            
            # Category breakdown
            category_spending = {}
            for t in transaction_data:
                if t['type'] == 'expense':
                    cat = t['category']
                    category_spending[cat] = category_spending.get(cat, 0) + t['amount']
            
            prompt = f"""
            You are a personal finance advisor analyzing a user's spending patterns. Based on the following 30-day financial data, provide 3-5 key insights:
            
            Financial Summary:
            - Total Income: ${total_income:.2f}
            - Total Expenses: ${total_expenses:.2f}
            - Net: ${total_income - total_expenses:.2f}
            
            Spending by Category:
            {json.dumps(category_spending, indent=2)}
            
            Recent Transactions (sample):
            {json.dumps(transaction_data[:10], indent=2)}
            
            Provide insights in this format:
            1. [Insight about spending patterns]
            2. [Insight about budget balance]
            3. [Insight about category trends]
            4. [Actionable recommendation]
            5. [Future planning suggestion]
            
            Keep each insight concise (1-2 sentences) and actionable. Focus on patterns, trends, and practical advice.
            """
            
            response = self.model.generate_content(prompt)
            insights_text = response.text.strip()
            
            # Parse insights into list
            insights = []
            for line in insights_text.split('\n'):
                line = line.strip()
                if line and (line.startswith(tuple('12345')) or line.startswith('•') or line.startswith('-')):
                    # Clean up formatting
                    insight = line.split('.', 1)[-1].strip() if '.' in line else line
                    insights.append(insight)
            
            return insights[:5] if insights else ["Your financial data looks good! Keep tracking your expenses."]
            
        except Exception as e:
            print(f"Error generating insights: {e}")
            return ["Unable to generate insights at this time. Please try again later."]
    
    def generate_savings_tips(self, spending_data: Dict[str, float]) -> List[str]:
        """Generate personalized savings tips based on spending patterns"""
        try:
            if not spending_data:
                return ["Start tracking your expenses to get personalized savings tips!"]
            
            total_spending = sum(spending_data.values())
            
            prompt = f"""
            You are a financial advisor specializing in savings strategies. Based on the user's monthly spending patterns, provide 4-6 specific, actionable savings tips.
            
            Monthly Spending by Category:
            {json.dumps(spending_data, indent=2)}
            
            Total Monthly Spending: ${total_spending:.2f}
            
            Provide tips in this format:
            1. [Specific tip for highest spending category]
            2. [General money-saving strategy]
            3. [Tip for reducing recurring expenses]
            4. [Investment or savings strategy]
            5. [Behavioral change suggestion]
            6. [Long-term financial planning tip]
            
            Requirements:
            - Each tip should be specific and actionable
            - Focus on the user's actual spending categories
            - Include both short-term and long-term strategies
            - Keep each tip to 1-2 sentences
            - Be encouraging and practical
            """
            
            response = self.model.generate_content(prompt)
            tips_text = response.text.strip()
            
            # Parse tips into list
            tips = []
            for line in tips_text.split('\n'):
                line = line.strip()
                if line and (line.startswith(tuple('123456')) or line.startswith('•') or line.startswith('-')):
                    # Clean up formatting
                    tip = line.split('.', 1)[-1].strip() if '.' in line else line
                    tips.append(tip)
            
            return tips[:6] if tips else ["Consider reviewing your spending habits to identify areas for savings."]
            
        except Exception as e:
            print(f"Error generating savings tips: {e}")
            return ["Unable to generate savings tips at this time. Please try again later."]
    
    def suggest_budget(self, monthly_income: float, spending_patterns: Dict[str, float]) -> Dict[str, Any]:
        """Generate budget suggestions based on income and spending history"""
        try:
            prompt = f"""
            You are a certified financial planner creating a monthly budget recommendation. Based on the user's financial data, suggest an optimal budget allocation.
            
            User's Financial Profile:
            - Average Monthly Income: ${monthly_income:.2f}
            - Historical Average Spending by Category:
            {json.dumps(spending_patterns, indent=2)}
            
            Provide budget suggestions following the 50/30/20 rule as a baseline, but adjust based on the user's actual spending patterns.
            
            Return your response in this exact JSON format:
            {{
                "total_budget": [recommended monthly budget],
                "category_allocations": {{
                    "Food & Dining": [amount],
                    "Transportation": [amount],
                    "Bills & Utilities": [amount],
                    "Entertainment": [amount],
                    "Shopping": [amount],
                    "Healthcare": [amount],
                    "Education": [amount],
                    "Travel": [amount],
                    "Other": [amount]
                }},
                "savings_allocation": [amount for savings],
                "emergency_fund_suggestion": [amount],
                "key_recommendations": [
                    "recommendation 1",
                    "recommendation 2",
                    "recommendation 3"
                ]
            }}
            
            Ensure the category allocations sum to no more than 80% of income, leaving 20% for savings and emergency fund.
            """
            
            response = self.model.generate_content(prompt)
            
            # Try to parse JSON response
            try:
                suggestions = json.loads(response.text.strip())
                return suggestions
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                return self._create_fallback_budget(monthly_income, spending_patterns)
                
        except Exception as e:
            print(f"Error generating budget suggestions: {e}")
            return self._create_fallback_budget(monthly_income, spending_patterns)
    
    def _create_fallback_budget(self, monthly_income: float, spending_patterns: Dict[str, float]) -> Dict[str, Any]:
        """Create a fallback budget using simple 50/30/20 rule"""
        # 50% needs, 30% wants, 20% savings
        needs_budget = monthly_income * 0.5
        wants_budget = monthly_income * 0.3
        savings_budget = monthly_income * 0.2
        
        return {
            "total_budget": monthly_income * 0.8,  # 80% for expenses
            "category_allocations": {
                "Food & Dining": needs_budget * 0.4,
                "Transportation": needs_budget * 0.3,
                "Bills & Utilities": needs_budget * 0.3,
                "Entertainment": wants_budget * 0.4,
                "Shopping": wants_budget * 0.3,
                "Healthcare": wants_budget * 0.1,
                "Education": wants_budget * 0.1,
                "Travel": wants_budget * 0.1,
                "Other": 100
            },
            "savings_allocation": savings_budget * 0.7,
            "emergency_fund_suggestion": savings_budget * 0.3,
            "key_recommendations": [
                "Follow the 50/30/20 rule: 50% needs, 30% wants, 20% savings",
                "Build an emergency fund covering 3-6 months of expenses",
                "Track all expenses to identify areas for improvement"
            ]
        }
    
    def analyze_spending_anomalies(self, transaction_data: List[Dict]) -> List[str]:
        """Detect unusual spending patterns"""
        try:
            if len(transaction_data) < 10:
                return []
            
            prompt = f"""
            Analyze these recent transactions for any unusual spending patterns or anomalies:
            
            {json.dumps(transaction_data, indent=2)}
            
            Look for:
            - Unusually large transactions
            - Sudden changes in spending categories
            - Potential duplicate transactions
            - Irregular patterns compared to normal behavior
            
            Return only significant anomalies as a list of brief observations. If no anomalies, return an empty response.
            """
            
            response = self.model.generate_content(prompt)
            anomalies_text = response.text.strip()
            
            if not anomalies_text or anomalies_text.lower() in ['none', 'no anomalies', '']:
                return []
            
            # Parse anomalies
            anomalies = []
            for line in anomalies_text.split('\n'):
                line = line.strip()
                if line and not line.startswith('Analysis:'):
                    anomalies.append(line.lstrip('•-* '))
            
            return anomalies[:5]  # Limit to 5 anomalies
            
        except Exception as e:
            print(f"Error analyzing spending anomalies: {e}")
            return []
    
    def get_financial_advice(self, question: str, user_context: Dict = None) -> str:
        """Get general financial advice based on user question and context"""
        try:
            context_info = ""
            if user_context:
                context_info = f"""
                User's Financial Context:
                - Monthly Income: ${user_context.get('income', 0):.2f}
                - Monthly Expenses: ${user_context.get('expenses', 0):.2f}
                - Top Spending Categories: {', '.join(user_context.get('top_categories', []))}
                """
            
            prompt = f"""
            You are a certified financial advisor providing helpful, practical advice. Answer the user's question with actionable guidance.
            
            {context_info}
            
            User's Question: {question}
            
            Provide a clear, helpful response that:
            1. Directly addresses their question
            2. Gives specific, actionable advice
            3. Considers their financial context if provided
            4. Includes relevant tips or warnings
            5. Stays within 3-4 sentences
            
            Response:
            """
            
            response = self.model.generate_content(prompt)
            return response.text.strip()
            
        except Exception as e:
            print(f"Error getting financial advice: {e}")
            return "I'm unable to provide advice at this time. Please consult with a financial professional for personalized guidance."
    
    def create_savings_plan(self, goal_amount: float, target_months: int, current_income: float) -> Dict[str, Any]:
        """Create a savings plan to reach a specific goal"""
        try:
            monthly_target = goal_amount / target_months if target_months > 0 else goal_amount
            
            prompt = f"""
            Create a savings plan to help reach a financial goal:
            
            Goal Details:
            - Target Amount: ${goal_amount:.2f}
            - Timeline: {target_months} months
            - Monthly Income: ${current_income:.2f}
            - Required Monthly Savings: ${monthly_target:.2f}
            
            Provide a JSON response with a practical savings plan:
            {{
                "monthly_savings_target": [amount],
                "percentage_of_income": [percentage],
                "feasibility_rating": "[Easy/Moderate/Challenging/Difficult]",
                "specific_strategies": [
                    "strategy 1",
                    "strategy 2",
                    "strategy 3"
                ],
                "milestone_checkpoints": [
                    {{"month": 3, "target_amount": [amount], "milestone": "description"}},
                    {{"month": 6, "target_amount": [amount], "milestone": "description"}}
                ],
                "potential_obstacles": [
                    "obstacle 1",
                    "obstacle 2"
                ],
                "success_tips": [
                    "tip 1",
                    "tip 2",
                    "tip 3"
                ]
            }}
            """
            
            response = self.model.generate_content(prompt)
            
            try:
                plan = json.loads(response.text.strip())
                return plan
            except json.JSONDecodeError:
                return self._create_fallback_savings_plan(goal_amount, target_months, current_income)
                
        except Exception as e:
            print(f"Error creating savings plan: {e}")
            return self._create_fallback_savings_plan(goal_amount, target_months, current_income)
    
    def _create_fallback_savings_plan(self, goal_amount: float, target_months: int, current_income: float) -> Dict[str, Any]:
        """Fallback savings plan if AI generation fails"""
        monthly_target = goal_amount / target_months if target_months > 0 else goal_amount
        percentage = (monthly_target / current_income * 100) if current_income > 0 else 0
        
        feasibility = "Easy" if percentage < 10 else "Moderate" if percentage < 20 else "Challenging" if percentage < 30 else "Difficult"
        
        return {
            "monthly_savings_target": monthly_target,
            "percentage_of_income": percentage,
            "feasibility_rating": feasibility,
            "specific_strategies": [
                "Set up automatic transfers to savings account",
                "Review and reduce unnecessary subscriptions",
                "Use the envelope method for discretionary spending"
            ],
            "milestone_checkpoints": [
                {"month": target_months // 3, "target_amount": goal_amount * 0.33, "milestone": "First third of goal reached"},
                {"month": target_months // 2, "target_amount": goal_amount * 0.5, "milestone": "Halfway to your goal"}
            ],
            "potential_obstacles": [
                "Unexpected expenses",
                "Income fluctuations"
            ],
            "success_tips": [
                "Track progress weekly",
                "Celebrate small milestones",
                "Adjust plan if circumstances change"
            ]
        }
    
    def get_expense_reduction_suggestions(self, high_spending_categories: Dict[str, float]) -> List[str]:
        """Get specific suggestions for reducing expenses in high-spending categories"""
        try:
            if not high_spending_categories:
                return ["Track your expenses for better reduction suggestions."]
            
            # Sort categories by spending amount
            sorted_categories = sorted(high_spending_categories.items(), key=lambda x: x[1], reverse=True)
            top_3_categories = sorted_categories[:3]
            
            prompt = f"""
            Provide specific expense reduction strategies for these high-spending categories:
            
            Top Spending Categories:
            {json.dumps(dict(top_3_categories), indent=2)}
            
            For each category, provide 2-3 specific, actionable tips to reduce spending. Format as:
            
            [Category Name]:
            - [Specific tip 1]
            - [Specific tip 2]
            
            Focus on practical, realistic strategies that don't sacrifice quality of life unnecessarily.
            """
            
            response = self.model.generate_content(prompt)
            suggestions_text = response.text.strip()
            
            # Parse suggestions into a clean list
            suggestions = []
            current_category = None
            
            for line in suggestions_text.split('\n'):
                line = line.strip()
                if line.endswith(':') and not line.startswith('-'):
                    current_category = line.replace(':', '')
                elif line.startswith('-') or line.startswith('•'):
                    tip = line.lstrip('-• ').strip()
                    if current_category and tip:
                        suggestions.append(f"{current_category}: {tip}")
            
            return suggestions[:8] if suggestions else ["Review your largest expense categories for potential savings."]
            
        except Exception as e:
            print(f"Error generating expense reduction suggestions: {e}")
            return ["Unable to generate reduction suggestions at this time."]
    
    def generate_financial_report(self, summary_data: Dict[str, Any]) -> str:
        """Generate a comprehensive financial report"""
        try:
            prompt = f"""
            Create a brief financial health report based on this data:
            
            {json.dumps(summary_data, indent=2)}
            
            Include:
            1. Overall financial health assessment (1 paragraph)
            2. Key strengths in their financial habits
            3. Areas for improvement
            4. Priority recommendations for next month
            
            Keep the tone encouraging but honest. Limit to 4-5 sentences total.
            """
            
            response = self.model.generate_content(prompt)
            return response.text.strip()
            
        except Exception as e:
            print(f"Error generating financial report: {e}")
            return "Your financial tracking is on the right track. Keep monitoring your expenses and savings to build better financial habits."