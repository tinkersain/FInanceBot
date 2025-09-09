import os
import json
import uuid
from datetime import datetime
from collections import defaultdict
from flask import Flask, jsonify, request, session
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'fallback-secret-key-12345')

# Try to import and configure Gemini
try:
    import google.generativeai as genai
    api_key = os.environ.get('GEMINI_API_KEY')
    if api_key:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-pro')
        GEMINI_AVAILABLE = True
        print("✅ Gemini AI configured successfully")
    else:
        GEMINI_AVAILABLE = False
        print("⚠️ GEMINI_API_KEY not found - AI features will be limited")
except ImportError:
    GEMINI_AVAILABLE = False
    print("⚠️ google-generativeai not installed - AI features disabled")
except Exception as e:
    GEMINI_AVAILABLE = False
    print(f"⚠️ Gemini configuration failed: {e}")

# In-memory storage
user_data = defaultdict(lambda: {
    'expenses': [],
    'income': [],
    'budgets': {},
    'chat_history': []
})

class PersonalFinanceBot:
    def generate_response(self, user_message, user_id):
        """Generate AI response"""
        if not GEMINI_AVAILABLE:
            return "I'm a basic version of the finance bot. AI features are not available right now. You can still track expenses and income!"
        
        try:
            # Get user context
            data = user_data[user_id]
            current_month = datetime.now().strftime('%Y-%m')
            
            monthly_income = sum(item['amount'] for item in data['income'] 
                               if item['date'].startswith(current_month))
            monthly_expenses = sum(item['amount'] for item in data['expenses'] 
                                 if item['date'].startswith(current_month))
            
            context = f"""
            You are a helpful Personal Finance Assistant. 
            User's current month stats:
            - Income: ${monthly_income:.2f}
            - Expenses: ${monthly_expenses:.2f}
            - Net: ${monthly_income - monthly_expenses:.2f}
            
            User question: {user_message}
            
            Provide helpful financial advice.
            """
            
            response = model.generate_content(context)
            return response.text
        except Exception as e:
            return f"I encountered an error: {str(e)}. You can still use the expense tracking features!"

finance_bot = PersonalFinanceBot()

# Route: Home page with embedded HTML
@app.route('/')
def home():
    return '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Personal Finance Bot</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/3.9.1/chart.min.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            color: #333;
            padding: 20px;
        }
        .container { max-width: 1200px; margin: 0 auto; }
        .header { text-align: center; color: white; margin-bottom: 30px; }
        .header h1 { font-size: 2.5rem; margin-bottom: 10px; }
        .dashboard {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .card {
            background: white;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
            transition: transform 0.3s ease;
        }
        .card:hover { transform: translateY(-5px); }
        .card h3 { color: #4a5568; margin-bottom: 10px; }
        .card .amount { font-size: 2rem; font-weight: bold; margin-bottom: 5px; }
        .income .amount { color: #28a745; }
        .expenses .amount { color: #dc3545; }
        .savings .amount { color: #007bff; }
        .main-content {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
        }
        .chat-section {
            background: white;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
            height: 600px;
            display: flex;
            flex-direction: column;
        }
        .chat-messages {
            flex: 1;
            overflow-y: auto;
            margin-bottom: 20px;
            padding-right: 10px;
        }
        .message {
            margin-bottom: 15px;
            padding: 12px 16px;
            border-radius: 12px;
            max-width: 80%;
        }
        .user-message {
            background: #667eea;
            color: white;
            margin-left: auto;
        }
        .bot-message {
            background: #f7fafc;
            color: #2d3748;
            border: 1px solid #e2e8f0;
        }
        .chat-input {
            display: flex;
            gap: 10px;
        }
        .chat-input input {
            flex: 1;
            padding: 12px 16px;
            border: 2px solid #e2e8f0;
            border-radius: 25px;
            font-size: 1rem;
        }
        .chat-input button, .btn {
            padding: 12px 24px;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 25px;
            cursor: pointer;
            font-weight: bold;
            transition: background 0.3s ease;
        }
        .btn { border-radius: 8px; width: 100%; }
        .chat-input button:hover, .btn:hover { background: #5a67d8; }
        .finance-tools { display: flex; flex-direction: column; gap: 20px; }
        .tabs {
            display: flex;
            border-bottom: 2px solid #e2e8f0;
            margin-bottom: 20px;
        }
        .tab {
            padding: 10px 20px;
            cursor: pointer;
            border-bottom: 2px solid transparent;
            transition: all 0.3s ease;
        }
        .tab.active {
            border-bottom-color: #667eea;
            color: #667eea;
            font-weight: bold;
        }
        .tab-content { display: none; }
        .tab-content.active { display: block; }
        .form-group { margin-bottom: 15px; }
        .form-group label {
            display: block;
            margin-bottom: 5px;
            font-weight: bold;
            color: #4a5568;
        }
        .form-group input, .form-group select {
            width: 100%;
            padding: 10px 12px;
            border: 2px solid #e2e8f0;
            border-radius: 8px;
            font-size: 1rem;
        }
        .loading { display: none; text-align: center; color: #666; padding: 20px; }
        .chart-container { height: 300px; margin-top: 20px; }
        .transactions { max-height: 200px; overflow-y: auto; }
        .transaction {
            display: flex;
            justify-content: space-between;
            padding: 10px 0;
            border-bottom: 1px solid #e2e8f0;
        }
        .amount.positive { color: #28a745; font-weight: bold; }
        .amount.negative { color: #dc3545; font-weight: bold; }
        @media (max-width: 768px) {
            .main-content, .dashboard { grid-template-columns: 1fr; }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>💰 Personal Finance Bot</h1>
            <p>Track spending, get AI-powered financial advice</p>
        </div>

        <div class="dashboard">
            <div class="card income">
                <h3>Monthly Income</h3>
                <div class="amount" id="monthly-income">$0.00</div>
            </div>
            <div class="card expenses">
                <h3>Monthly Expenses</h3>
                <div class="amount" id="monthly-expenses">$0.00</div>
            </div>
            <div class="card savings">
                <h3>Net Savings</h3>
                <div class="amount" id="net-savings">$0.00</div>
            </div>
        </div>

        <div class="main-content">
            <div class="chat-section">
                <h3>💬 AI Finance Assistant</h3>
                <div class="chat-messages" id="chat-messages">
                    <div class="message bot-message">
                        <p>Hi! I'm your personal finance assistant. Ask me about budgeting, savings, or financial advice!</p>
                    </div>
                </div>
                <div class="loading" id="chat-loading">Thinking...</div>
                <div class="chat-input">
                    <input type="text" id="chat-input" placeholder="Ask about your finances...">
                    <button onclick="sendMessage()">Send</button>
                </div>
            </div>

            <div class="finance-tools">
                <div class="card">
                    <div class="tabs">
                        <div class="tab active" onclick="switchTab('add-expense')">Add Expense</div>
                        <div class="tab" onclick="switchTab('add-income')">Add Income</div>
                        <div class="tab" onclick="switchTab('set-budget')">Set Budget</div>
                    </div>

                    <div id="add-expense" class="tab-content active">
                        <form onsubmit="addExpense(event)">
                            <div class="form-group">
                                <label>Amount ($)</label>
                                <input type="number" step="0.01" min="0" required name="amount">
                            </div>
                            <div class="form-group">
                                <label>Category</label>
                                <select required name="category">
                                    <option value="">Select category</option>
                                    <option value="Food">Food & Dining</option>
                                    <option value="Transportation">Transportation</option>
                                    <option value="Shopping">Shopping</option>
                                    <option value="Entertainment">Entertainment</option>
                                    <option value="Bills">Bills & Utilities</option>
                                    <option value="Healthcare">Healthcare</option>
                                    <option value="Other">Other</option>
                                </select>
                            </div>
                            <div class="form-group">
                                <label>Description</label>
                                <input type="text" name="description" placeholder="Optional">
                            </div>
                            <div class="form-group">
                                <label>Date</label>
                                <input type="date" name="date" required>
                            </div>
                            <button type="submit" class="btn">Add Expense</button>
                        </form>
                    </div>

                    <div id="add-income" class="tab-content">
                        <form onsubmit="addIncome(event)">
                            <div class="form-group">
                                <label>Amount ($)</label>
                                <input type="number" step="0.01" min="0" required name="amount">
                            </div>
                            <div class="form-group">
                                <label>Source</label>
                                <select required name="source">
                                    <option value="">Select source</option>
                                    <option value="Salary">Salary</option>
                                    <option value="Freelance">Freelance</option>
                                    <option value="Investment">Investment</option>
                                    <option value="Gift">Gift</option>
                                    <option value="Other">Other</option>
                                </select>
                            </div>
                            <div class="form-group">
                                <label>Description</label>
                                <input type="text" name="description" placeholder="Optional">
                            </div>
                            <div class="form-group">
                                <label>Date</label>
                                <input type="date" name="date" required>
                            </div>
                            <button type="submit" class="btn">Add Income</button>
                        </form>
                    </div>

                    <div id="set-budget" class="tab-content">
                        <form onsubmit="setBudget(event)">
                            <div class="form-group">
                                <label>Category</label>
                                <select required name="category">
                                    <option value="">Select category</option>
                                    <option value="Food">Food & Dining</option>
                                    <option value="Transportation">Transportation</option>
                                    <option value="Shopping">Shopping</option>
                                    <option value="Entertainment">Entertainment</option>
                                    <option value="Bills">Bills & Utilities</option>
                                    <option value="Healthcare">Healthcare</option>
                                    <option value="Other">Other</option>
                                </select>
                            </div>
                            <div class="form-group">
                                <label>Monthly Budget ($)</label>
                                <input type="number" step="0.01" min="0" required name="amount">
                            </div>
                            <button type="submit" class="btn">Set Budget</button>
                        </form>
                    </div>
                </div>

                <div class="card">
                    <h3>📊 Expense Chart</h3>
                    <div class="chart-container">
                        <canvas id="expense-chart"></canvas>
                    </div>
                </div>

                <div class="card">
                    <h3>📋 Recent Transactions</h3>
                    <div class="transactions" id="recent-transactions">
                        <p>No transactions yet. Add some income or expenses!</p>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        let expenseChart = null;

        // Set today's date as default
        document.addEventListener('DOMContentLoaded', function() {
            const today = new Date().toISOString().split('T')[0];
            document.querySelectorAll('input[type="date"]').forEach(input => {
                input.value = today;
            });
            loadDashboardData();
        });

        function switchTab(tabName) {
            document.querySelectorAll('.tab').forEach(tab => tab.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
            event.target.classList.add('active');
            document.getElementById(tabName).classList.add('active');
        }

        async function sendMessage() {
            const input = document.getElementById('chat-input');
            const message = input.value.trim();
            if (!message) return;
            
            addMessageToChat(message, 'user');
            input.value = '';
            document.getElementById('chat-loading').style.display = 'block';
            
            try {
                const response = await fetch('/api/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ message: message })
                });
                
                const data = await response.json();
                document.getElementById('chat-loading').style.display = 'none';
                
                if (data.status === 'success') {
                    addMessageToChat(data.response, 'bot');
                } else {
                    addMessageToChat('Sorry, I encountered an error.', 'bot');
                }
            } catch (error) {
                document.getElementById('chat-loading').style.display = 'none';
                addMessageToChat('Connection error. Please try again.', 'bot');
            }
        }

        function addMessageToChat(message, sender) {
            const chatMessages = document.getElementById('chat-messages');
            const messageDiv = document.createElement('div');
            messageDiv.className = `message ${sender}-message`;
            messageDiv.innerHTML = `<p>${message}</p>`;
            chatMessages.appendChild(messageDiv);
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }

        document.getElementById('chat-input').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') sendMessage();
        });

        async function addExpense(event) {
            event.preventDefault();
            const form = event.target;
            const formData = new FormData(form);
            
            const expenseData = {
                amount: formData.get('amount'),
                category: formData.get('category'),
                description: formData.get('description'),
                date: formData.get('date')
            };
            
            try {
                const response = await fetch('/api/add-expense', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(expenseData)
                });
                
                const data = await response.json();
                if (data.status === 'success') {
                    form.reset();
                    form.querySelector('input[name="date"]').value = new Date().toISOString().split('T')[0];
                    loadDashboardData();
                    addMessageToChat(`Added expense: $${expenseData.amount} for ${expenseData.category}`, 'bot');
                }
            } catch (error) {
                console.error('Error adding expense:', error);
            }
        }

        async function addIncome(event) {
            event.preventDefault();
            const form = event.target;
            const formData = new FormData(form);
            
            const incomeData = {
                amount: formData.get('amount'),
                source: formData.get('source'),
                description: formData.get('description'),
                date: formData.get('date')
            };
            
            try {
                const response = await fetch('/api/add-income', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(incomeData)
                });
                
                const data = await response.json();
                if (data.status === 'success') {
                    form.reset();
                    form.querySelector('input[name="date"]').value = new Date().toISOString().split('T')[0];
                    loadDashboardData();
                    addMessageToChat(`Added income: $${incomeData.amount} from ${incomeData.source}`, 'bot');
                }
            } catch (error) {
                console.error('Error adding income:', error);
            }
        }

        async function setBudget(event) {
            event.preventDefault();
            const form = event.target;
            const formData = new FormData(form);
            
            const budgetData = {
                category: formData.get('category'),
                amount: formData.get('amount')
            };
            
            try {
                const response = await fetch('/api/set-budget', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(budgetData)
                });
                
                const data = await response.json();
                if (data.status === 'success') {
                    form.reset();
                    addMessageToChat(`Budget set: $${budgetData.amount} for ${budgetData.category}`, 'bot');
                }
            } catch (error) {
                console.error('Error setting budget:', error);
            }
        }

        async function loadDashboardData() {
            try {
                const response = await fetch('/api/dashboard-data');
                const data = await response.json();
                
                document.getElementById('monthly-income').textContent = `$${data.income.toFixed(2)}`;
                document.getElementById('monthly-expenses').textContent = `$${data.expenses.toFixed(2)}`;
                document.getElementById('net-savings').textContent = `$${data.savings.toFixed(2)}`;
                
                updateExpenseChart(data.expense_categories);
                updateRecentTransactions(data.recent_transactions);
            } catch (error) {
                console.error('Error loading dashboard data:', error);
            }
        }

        function updateExpenseChart(categories) {
            const ctx = document.getElementById('expense-chart').getContext('2d');
            
            if (expenseChart) expenseChart.destroy();
            
            const labels = Object.keys(categories);
            const amounts = Object.values(categories);
            
            if (labels.length === 0) {
                ctx.font = '16px Arial';
                ctx.fillStyle = '#666';
                ctx.textAlign = 'center';
                ctx.fillText('No expenses yet', ctx.canvas.width / 2, ctx.canvas.height / 2);
                return;
            }
            
            expenseChart = new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: labels,
                    datasets: [{
                        data: amounts,
                        backgroundColor: ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF', '#FF9F40'],
                        borderWidth: 2,
                        borderColor: '#fff'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'bottom' }
                    }
                }
            });
        }

        function updateRecentTransactions(transactions) {
            const container = document.getElementById('recent-transactions');
            
            if (!transactions || transactions.length === 0) {
                container.innerHTML = '<p>No transactions yet.</p>';
                return;
            }
            
            const transactionsHTML = transactions.map(transaction => {
                const amountClass = transaction.type === 'income' ? 'positive' : 'negative';
                const amountText = transaction.type === 'income' ? 
                    `+$${transaction.amount.toFixed(2)}` : 
                    `-$${Math.abs(transaction.amount).toFixed(2)}`;
                
                return `
                    <div class="transaction">
                        <div>
                            <strong>${transaction.description || transaction.category || transaction.source}</strong>
                            <br><small>${transaction.date}</small>
                        </div>
                        <div class="amount ${amountClass}">${amountText}</div>
                    </div>
                `;
            }).join('');
            
            container.innerHTML = transactionsHTML;
        }
    </script>
</body>
</html>
    '''

# API Routes
@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.get_json()
        user_message = data.get('message', '')
        user_id = session.get('user_id')
        
        if not user_id:
            user_id = str(uuid.uuid4())
            session['user_id'] = user_id
        
        bot_response = finance_bot.generate_response(user_message, user_id)
        
        user_data[user_id]['chat_history'].append({
            'user': user_message,
            'bot': bot_response,
            'timestamp': datetime.now().isoformat()
        })
        
        return jsonify({'response': bot_response, 'status': 'success'})
    except Exception as e:
        return jsonify({'response': f'Error: {str(e)}', 'status': 'error'}), 500

@app.route('/api/add-expense', methods=['POST'])
def add_expense():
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
        
        return jsonify({'status': 'success', 'expense': expense})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 400

@app.route('/api/add-income', methods=['POST'])
def add_income():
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
        
        return jsonify({'status': 'success', 'income': income})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 400

@app.route('/api/set-budget', methods=['POST'])
def set_budget():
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
        
        return jsonify({'status': 'success', 'message': f'Budget set for {category}'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 400

@app.route('/api/dashboard-data')
def dashboard_data():
    try:
        user_id = session.get('user_id')
        
        if not user_id:
            return jsonify({
                'income': 0, 'expenses': 0, 'savings': 0,
                'expense_categories': {}, 'recent_transactions': []
            })
        
        data = user_data[user_id]
        current_month = datetime.now().strftime('%Y-%m')
        
        monthly_income = sum(item['amount'] for item in data['income'] 
                           if item['date'].startswith(current_month))
        monthly_expenses = sum(item['amount'] for item in data['expenses'] 
                             if item['date'].startswith(current_month))
        
        expense_categories = defaultdict(float)
        for expense in data['expenses']:
            if expense['date'].startswith(current_month):
                expense_categories[expense['category']] += expense['amount']
        
        all_transactions = []
        for expense in data['expenses'][-10:]:
            all_transactions.append({
                'type': 'expense', 'amount': -expense['amount'],
                'description': expense['description'], 'category': expense['category'],
                'date': expense['date']
            })
        
        for income in data['income'][-10:]:
            all_transactions.append({
                'type': 'income', 'amount': income['amount'],
                'description': income['description'], 'source': income['source'],
                'date': income['date']
            })
        
        all_transactions.sort(key=lambda x: x['date'], reverse=True)
        
        return jsonify({
            'income': monthly_income,
            'expenses': monthly_expenses,
            'savings': monthly_income - monthly_expenses,
            'expense_categories': dict(expense_categories),
            'recent_transactions': all_transactions[:10]
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/health')
def health():
    return jsonify({
        'status': 'ok',
        'gemini_available': GEMINI_AVAILABLE,
        'timestamp': datetime.now().isoformat()
    })

if __name__ == '__main__':
    print("🚀 Starting Personal Finance Bot")
    print(f"📊 Gemini AI: {'✅ Available' if GEMINI_AVAILABLE else '❌ Not Available'}")
    print(f"🔑 API Key: {'✅ Configured' if os.environ.get('GEMINI_API_KEY') else '❌ Missing'}")
    print("🌐 Server starting at http://127.0.0.1:5000")
    app.run(debug=True, host='127.0.0.1', port=5000)