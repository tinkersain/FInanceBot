import os
import json
import google.generativeai as genai
from flask import Flask, render_template, request, jsonify, session, flash, redirect, url_for
from datetime import datetime, timedelta
import uuid
from collections import defaultdict
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'debug-secret-key-12345')

# Configure Gemini AI
api_key = os.environ.get('GEMINI_API_KEY')
if api_key:
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-pro')
else:
    print("WARNING: GEMINI_API_KEY not found in environment variables")
    model = None

# In-memory storage
user_data = defaultdict(lambda: {
    'expenses': [],
    'income': [],
    'budgets': {},
    'savings_goals': [],
    'chat_history': []
})

class PersonalFinanceBot:
    def __init__(self):
        self.system_prompt = """
        You are a helpful Personal Finance Assistant. You help users with:
        1. Tracking expenses and income
        2. Creating and managing budgets
        3. Providing savings tips and advice
        4. Analyzing spending patterns
        5. Setting and tracking financial goals
        
        Always provide practical, actionable advice. Be encouraging and supportive.
        """
    
    def get_user_context(self, user_id):
        """Get user's financial context for personalized advice"""
        data = user_data[user_id]
        
        # Calculate total income and expenses for current month
        current_month = datetime.now().strftime('%Y-%m')
        monthly_income = sum(item['amount'] for item in data['income'] 
                        if item['date'].startswith(current_month))
        monthly_expenses = sum(item['amount'] for item in data['expenses'] 
                            if item['date'].startswith(current_month))
        
        # Get expense categories
        expense_categories = defaultdict(float)
        for expense in data['expenses']:
            if expense['date'].startswith(current_month):
                expense_categories[expense['category']] += expense['amount']
        
        context = f"""
        User's Financial Summary:
        - Monthly Income: ${monthly_income:.2f}
        - Monthly Expenses: ${monthly_expenses:.2f}
        - Net Income: ${monthly_income - monthly_expenses:.2f}
        - Current Budgets: {json.dumps(data['budgets'], indent=2)}
        - Expense Categories: {dict(expense_categories)}
        """
        return context
    
    def generate_response(self, user_message, user_id):
        """Generate AI response with user context"""
        if not model:
            return "I'm sorry, but the AI service is not available right now. Please check your API key configuration."
        
        try:
            context = self.get_user_context(user_id)
            
            # Get recent chat history
            chat_history = user_data[user_id]['chat_history'][-5:]  # Last 5 messages
            history_text = "\n".join([f"User: {msg['user']}\nBot: {msg['bot']}" 
                                    for msg in chat_history])
            
            full_prompt = f"""
            {self.system_prompt}
            
            {context}
            
            Recent conversation:
            {history_text}
            
            Current user message: {user_message}
            
            Provide a helpful response based on the user's financial context and question.
            """
            
            response = model.generate_content(full_prompt)
            return response.text
        
        except Exception as e:
            return f"I'm sorry, I encountered an error: {str(e)}"

finance_bot = PersonalFinanceBot()

@app.route('/')
def index():
    """Main dashboard"""
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    """Main dashboard"""
    user_id = session.get('user_id')
    if not user_id:
        user_id = str(uuid.uuid4())
        session['user_id'] = user_id
    
    data_dict = user_data[user_id]
    current_month = datetime.now().strftime('%Y-%m')
    
    # Calculate monthly income and expenses
    monthly_income = sum(item['amount'] for item in data_dict['income'] 
                        if item['date'].startswith(current_month))
    monthly_expenses = sum(item['amount'] for item in data_dict['expenses'] 
                        if item['date'].startswith(current_month))
    
    # Calculate remaining budget
    current_budget = None
    total_budget = 0
    if data_dict['budgets']:
        total_budget = sum(budget['amount'] for budget in data_dict['budgets'].values())
        current_budget = {
            'total_budget': total_budget
        }
    
    remaining_budget = total_budget - monthly_expenses if total_budget > 0 else monthly_income - monthly_expenses
    
    # Get recent transactions (combine expenses and income)
    recent_transactions = []
    
    # Add recent expenses
    for expense in sorted(data_dict['expenses'], key=lambda x: x['timestamp'], reverse=True)[:5]:
        recent_transactions.append({
            'description': expense['description'],
            'amount': expense['amount'],
            'transaction_type': 'expense',
            'date': datetime.fromisoformat(expense['date']),
            'category': {'name': expense['category']}
        })
    
    # Add recent income
    for income in sorted(data_dict['income'], key=lambda x: x['timestamp'], reverse=True)[:5]:
        recent_transactions.append({
            'description': income['description'],
            'amount': income['amount'],
            'transaction_type': 'income',
            'date': datetime.fromisoformat(income['date']),
            'category': {'name': income['source']}
        })
    
    # Sort all transactions by timestamp and take top 10
    recent_transactions = sorted(recent_transactions, key=lambda x: x['date'], reverse=True)[:10]
    
    # Prepare data for template
    dashboard_data = {
        'monthly_income': monthly_income,
        'monthly_expenses': monthly_expenses,
        'remaining_budget': remaining_budget,
        'current_budget': current_budget,
        'recent_transactions': recent_transactions
    }
    
    return render_template('dashboard.html', data=dashboard_data)

# ADD MISSING ROUTES
@app.route('/transactions')
def transactions():
    """Transactions page"""
    user_id = session.get('user_id')
    if not user_id:
        user_id = str(uuid.uuid4())
        session['user_id'] = user_id
    
    data = user_data[user_id]
    
    # Combine expenses and income for display
    all_transactions = []
    
    for expense in data['expenses']:
        all_transactions.append({
            'id': expense['id'],
            'type': 'expense',
            'amount': expense['amount'],
            'description': expense['description'],
            'category': expense['category'],
            'date': expense['date'],
            'timestamp': expense['timestamp'],
            'transaction_type': 'expense'  # Add this for template consistency
        })
    
    for income in data['income']:
        all_transactions.append({
            'id': income['id'],
            'type': 'income',
            'amount': income['amount'],
            'description': income['description'],
            'source': income['source'],
            'date': income['date'],
            'timestamp': income['timestamp'],
            'transaction_type': 'income'  # Add this for template consistency
        })
    
    # Sort by timestamp (newest first)
    all_transactions.sort(key=lambda x: x['timestamp'], reverse=True)
    
    # Convert date strings to datetime objects for template
    for transaction in all_transactions:
        if isinstance(transaction['date'], str):
            transaction['date'] = datetime.fromisoformat(transaction['date'])
    
    # Create a simple pagination-like object to match template expectations
    class SimplePagination:
        def __init__(self, items):
            self.items = items
            self.pages = 1
            self.page = 1
            self.has_prev = False
            self.has_next = False
            self.prev_num = None
            self.next_num = None
            
        def iter_pages(self):
            return [1]
    
    paginated_transactions = SimplePagination(all_transactions)
    
    # Get available categories for the filter dropdown
    categories = []
    all_categories = set()
    
    # Collect all unique categories from expenses
    for expense in data['expenses']:
        all_categories.add(expense['category'])
    
    # Add income sources as categories too
    for income in data['income']:
        all_categories.add(income['source'])
    
    # Convert to list of objects with name attribute (to match template expectations)
    categories = [{'id': cat, 'name': cat} for cat in sorted(all_categories)]
    
    return render_template('transactions.html', 
                         transactions=paginated_transactions,
                         categories=categories)

@app.route('/budget')
def budget():
    """Budget page"""
    user_id = session.get('user_id')
    if not user_id:
        user_id = str(uuid.uuid4())
        session['user_id'] = user_id
    
    data = user_data[user_id]
    current_month = datetime.now().strftime('%Y-%m')
    
    # Calculate current spending by category
    current_spending = defaultdict(float)
    for expense in data['expenses']:
        if expense['date'].startswith(current_month):
            current_spending[expense['category']] += expense['amount']
    
    # Calculate monthly income
    monthly_income = sum(item['amount'] for item in data['income'] 
                        if item['date'].startswith(current_month))
    
    budget_data = {
        'budgets': data['budgets'],
        'current_spending': dict(current_spending),
        'monthly_income': monthly_income
    }
    
    return render_template('budget.html', budget_data=budget_data)

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'ok',
        'api_key_configured': bool(os.environ.get('GEMINI_API_KEY')),
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat messages"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
            
        user_message = data.get('message', '')
        if not user_message:
            return jsonify({'error': 'No message provided'}), 400
            
        user_id = session.get('user_id')
        
        if not user_id:
            user_id = str(uuid.uuid4())
            session['user_id'] = user_id
        
        # Generate AI response
        bot_response = finance_bot.generate_response(user_message, user_id)
        
        # Store chat history
        user_data[user_id]['chat_history'].append({
            'user': user_message,
            'bot': bot_response,
            'timestamp': datetime.now().isoformat()
        })
        
        return jsonify({
            'response': bot_response,
            'status': 'success'
        })
    
    except Exception as e:
        print(f"Chat error: {str(e)}")  # Debug print
        return jsonify({
            'response': 'Sorry, I encountered an error processing your request.',
            'status': 'error',
            'error': str(e)
        }), 500

@app.route('/api/add-expense', methods=['POST'])
def add_expense():
    """Add a new expense"""
    try:
        data = request.get_json()
        user_id = session.get('user_id')
        
        if not user_id:
            user_id = str(uuid.uuid4())
            session['user_id'] = user_id
        
        expense = {
            'id': str(uuid.uuid4()),
            'amount': float(data['amount']),
            'category': data['category'],
            'description': data.get('description', ''),
            'date': data.get('date', datetime.now().strftime('%Y-%m-%d')),
            'timestamp': datetime.now().isoformat()
        }
        
        user_data[user_id]['expenses'].append(expense)
        
        return jsonify({
            'status': 'success',
            'message': 'Expense added successfully',
            'expense': expense
        })
    
    except Exception as e:
        print(f"Add expense error: {str(e)}")  # Debug print
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400

@app.route('/api/add-income', methods=['POST'])
def add_income():
    """Add income"""
    try:
        data = request.get_json()
        user_id = session.get('user_id')
        
        if not user_id:
            user_id = str(uuid.uuid4())
            session['user_id'] = user_id
        
        income = {
            'id': str(uuid.uuid4()),
            'amount': float(data['amount']),
            'source': data['source'],
            'description': data.get('description', ''),
            'date': data.get('date', datetime.now().strftime('%Y-%m-%d')),
            'timestamp': datetime.now().isoformat()
        }
        
        user_data[user_id]['income'].append(income)
        
        return jsonify({
            'status': 'success',
            'message': 'Income added successfully',
            'income': income
        })
    
    except Exception as e:
        print(f"Add income error: {str(e)}")  # Debug print
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400

@app.route('/api/set-budget', methods=['POST'])
def set_budget():
    """Set budget for a category"""
    try:
        data = request.get_json()
        user_id = session.get('user_id')
        
        if not user_id:
            user_id = str(uuid.uuid4())
            session['user_id'] = user_id
        
        category = data['category']
        amount = float(data['amount'])
        
        user_data[user_id]['budgets'][category] = {
            'amount': amount,
            'set_date': datetime.now().isoformat()
        }
        
        return jsonify({
            'status': 'success',
            'message': f'Budget set for {category}: ${amount:.2f}'
        })
    
    except Exception as e:
        print(f"Set budget error: {str(e)}")  # Debug print
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400

@app.route('/api/dashboard-data')
def dashboard_data():
    """Get dashboard data"""
    try:
        user_id = session.get('user_id')
        
        if not user_id:
            return jsonify({
                'income': 0,
                'expenses': 0,
                'savings': 0,
                'expense_categories': {},
                'recent_transactions': []
            })
        
        data = user_data[user_id]
        current_month = datetime.now().strftime('%Y-%m')
        
        # Calculate monthly totals
        monthly_income = sum(item['amount'] for item in data['income'] 
                        if item['date'].startswith(current_month))
        monthly_expenses = sum(item['amount'] for item in data['expenses'] 
                            if item['date'].startswith(current_month))
        
        # Calculate expense categories
        expense_categories = defaultdict(float)
        for expense in data['expenses']:
            if expense['date'].startswith(current_month):
                expense_categories[expense['category']] += expense['amount']
        
        # Get recent transactions
        all_transactions = []
        for expense in data['expenses'][-10:]:  # Last 10 expenses
            all_transactions.append({
                'type': 'expense',
                'amount': -expense['amount'],
                'description': expense['description'],
                'category': expense['category'],
                'date': expense['date']
            })
        
        for income in data['income'][-10:]:  # Last 10 income
            all_transactions.append({
                'type': 'income',
                'amount': income['amount'],
                'description': income['description'],
                'source': income['source'],
                'date': income['date']
            })
        
        # Sort by date
        all_transactions.sort(key=lambda x: x['date'], reverse=True)
        
        return jsonify({
            'income': monthly_income,
            'expenses': monthly_expenses,
            'savings': monthly_income - monthly_expenses,
            'expense_categories': dict(expense_categories),
            'recent_transactions': all_transactions[:10],
            'budgets': data['budgets']
        })
    
    except Exception as e:
        print(f"Dashboard data error: {str(e)}")  # Debug print
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/insights')
def get_insights():
    """Get AI insights about spending patterns"""
    try:
        user_id = session.get('user_id')
        
        if not user_id or not user_data[user_id]['expenses']:
            return jsonify({
                'insights': ["Add some transactions to get personalized insights!"],
                'status': 'success'
            })
        
        if model:
            response = finance_bot.generate_response(
                "Analyze my spending patterns and give me 3-5 key insights about my financial habits. Be specific and actionable.",
                user_id
            )
            insights = [insight.strip() for insight in response.split('\n') if insight.strip() and not insight.startswith('#')]
        else:
            insights = ["AI service unavailable. Please add your Gemini API key."]
        
        return jsonify({
            'insights': insights[:5],  # Limit to 5 insights
            'status': 'success'
        })
    
    except Exception as e:
        print(f"Insights error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/savings-tips')
def get_savings_tips():
    """Get personalized savings tips"""
    try:
        user_id = session.get('user_id')
        
        if not user_id:
            tips = [
                "Start tracking your expenses to understand where your money goes",
                "Set up automatic transfers to savings",
                "Create a budget using the 50/30/20 rule"
            ]
        else:
            # Generate personalized tips using AI
            if model:
                response = finance_bot.generate_response(
                    "Based on my financial data, give me 3-5 personalized savings tips. Be specific and actionable.",
                    user_id
                )
                tips = [tip.strip() for tip in response.split('\n') if tip.strip() and not tip.startswith('#')]
            else:
                tips = ["AI service unavailable. Please add your Gemini API key."]
        
        return jsonify({
            'tips': tips[:5],  # Limit to 5 tips
            'status': 'success'
        })
    
    except Exception as e:
        print(f"Savings tips error: {str(e)}")  # Debug print
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/budget-suggestions')
def get_budget_suggestions():
    """Get AI budget suggestions"""
    try:
        user_id = session.get('user_id')
        
        if not user_id or not user_data[user_id]['income']:
            return jsonify({
                'suggestions': {
                    'total_budget': 0,
                    'savings_allocation': 0,
                    'key_recommendations': ["Add income data to get budget suggestions"]
                },
                'status': 'success'
            })
        
        data = user_data[user_id]
        current_month = datetime.now().strftime('%Y-%m')
        monthly_income = sum(item['amount'] for item in data['income'] 
                        if item['date'].startswith(current_month))
        
        if model:
            response = finance_bot.generate_response(
                f"My monthly income is ${monthly_income:.2f}. Create a detailed budget plan using the 50/30/20 rule and give specific category allocations and recommendations.",
                user_id
            )
            
            # Parse the response for budget suggestions
            suggestions = {
                'total_budget': monthly_income,
                'savings_allocation': monthly_income * 0.20,
                'category_allocations': {
                    'Housing': monthly_income * 0.25,
                    'Transportation': monthly_income * 0.15,
                    'Food': monthly_income * 0.10,
                    'Entertainment': monthly_income * 0.10,
                    'Shopping': monthly_income * 0.10,
                    'Savings': monthly_income * 0.20,
                    'Emergency Fund': monthly_income * 0.10
                },
                'key_recommendations': [rec.strip() for rec in response.split('\n') 
                                    if rec.strip() and ('recommend' in rec.lower() or 'should' in rec.lower())][:5]
            }
        else:
            suggestions = {
                'total_budget': monthly_income,
                'savings_allocation': monthly_income * 0.20,
                'key_recommendations': ["AI service unavailable. Please add your Gemini API key."]
            }
        
        return jsonify({
            'suggestions': suggestions,
            'status': 'success'
        })
    
    except Exception as e:
        print(f"Budget suggestions error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/spending-summary')
def spending_summary():
    """Get spending summary for charts"""
    try:
        user_id = session.get('user_id')
        
        if not user_id:
            return jsonify({
                'category_spending': [],
                'daily_spending': [],
                'status': 'success'
            })
        
        data = user_data[user_id]
        current_month = datetime.now().strftime('%Y-%m')
        
        # Calculate category spending for current month
        category_spending = defaultdict(float)
        for expense in data['expenses']:
            if expense['date'].startswith(current_month):
                category_spending[expense['category']] += expense['amount']
        
        # Convert to list of dictionaries for chart
        category_data = [
            {'category': category, 'amount': amount}
            for category, amount in category_spending.items()
        ]
        
        # Calculate daily spending for current month
        daily_spending = defaultdict(float)
        for expense in data['expenses']:
            if expense['date'].startswith(current_month):
                daily_spending[expense['date']] += expense['amount']
        
        # Convert to list and sort by date
        daily_data = [
            {'date': date, 'amount': amount}
            for date, amount in daily_spending.items()
        ]
        daily_data.sort(key=lambda x: x['date'])
        
        return jsonify({
            'category_spending': category_data,
            'daily_spending': daily_data,
            'status': 'success'
        })
    
    except Exception as e:
        print(f"Spending summary error: {str(e)}")
        return jsonify({
            'category_spending': [],
            'daily_spending': [],
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/transactions', methods=['POST'])
def add_transaction():
    """Add a new transaction (income or expense)"""
    try:
        data = request.get_json()
        user_id = session.get('user_id')
        
        if not user_id:
            user_id = str(uuid.uuid4())
            session['user_id'] = user_id
        
        amount = float(data['amount'])
        description = data['description']
        transaction_type = data['transaction_type']
        date = data.get('date', datetime.now().strftime('%Y-%m-%d'))
        
        transaction = {
            'id': str(uuid.uuid4()),
            'amount': amount,
            'description': description,
            'date': date,
            'timestamp': datetime.now().isoformat()
        }
        
        if transaction_type == 'expense':
            transaction['category'] = data.get('category', 'Other')
            user_data[user_id]['expenses'].append(transaction)
        elif transaction_type == 'income':
            transaction['source'] = data.get('source', 'Other')
            user_data[user_id]['income'].append(transaction)
        else:
            return jsonify({
                'status': 'error',
                'error': 'Invalid transaction type'
            }), 400
        
        return jsonify({
            'status': 'success',
            'message': f'{transaction_type.title()} added successfully',
            'transaction': transaction
        })
    
    except Exception as e:
        print(f"Add transaction error: {str(e)}")
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 400

@app.route('/api/transactions/<transaction_id>', methods=['DELETE'])
def delete_transaction(transaction_id):
    """Delete a transaction"""
    try:
        user_id = session.get('user_id')
        
        if not user_id:
            return jsonify({
                'status': 'error',
                'error': 'User not found'
            }), 404
        
        data = user_data[user_id]
        
        # Try to find and remove from expenses
        for i, expense in enumerate(data['expenses']):
            if expense['id'] == transaction_id:
                removed_transaction = data['expenses'].pop(i)
                return jsonify({
                    'status': 'success',
                    'message': 'Expense deleted successfully',
                    'transaction': removed_transaction
                })
        
        # Try to find and remove from income
        for i, income in enumerate(data['income']):
            if income['id'] == transaction_id:
                removed_transaction = data['income'].pop(i)
                return jsonify({
                    'status': 'success',
                    'message': 'Income deleted successfully',
                    'transaction': removed_transaction
                })
        
        # Transaction not found
        return jsonify({
            'status': 'error',
            'error': 'Transaction not found'
        }), 404
    
    except Exception as e:
        print(f"Delete transaction error: {str(e)}")
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 400

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    print("Starting Personal Finance Bot...")
    print(f"API Key configured: {bool(os.environ.get('GEMINI_API_KEY'))}")
    print("Available routes:")
    for rule in app.url_map.iter_rules():
        print(f"  {rule.endpoint}: {rule.rule}")
    
    app.run(debug=True, host='0.0.0.0', port=5000)