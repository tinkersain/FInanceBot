from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

# Import db from app.py (will be initialized there)
from app import db

class User(db.Model):
    """User model for multi-user support (future enhancement)"""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    transactions = db.relationship('Transaction', backref='user', lazy=True)
    budgets = db.relationship('Budget', backref='user', lazy=True)
    savings_goals = db.relationship('SavingsGoal', backref='user', lazy=True)
    
    def __repr__(self):
        return f'<User {self.username}>'

class Category(db.Model):
    """Transaction categories"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.Text)
    color = db.Column(db.String(7), default='#3498db')  # Hex color for UI
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    transactions = db.relationship('Transaction', backref='category', lazy=True)
    
    def __repr__(self):
        return f'<Category {self.name}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'color': self.color
        }

class Transaction(db.Model):
    """Financial transactions (income and expenses)"""
    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    description = db.Column(db.String(200), nullable=False)
    transaction_type = db.Column(db.String(10), nullable=False)  # 'income' or 'expense'
    date = db.Column(db.Date, nullable=False, default=datetime.utcnow().date())
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Foreign keys
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # For future multi-user
    
    # Additional fields
    notes = db.Column(db.Text)
    is_recurring = db.Column(db.Boolean, default=False)
    recurring_frequency = db.Column(db.String(20))  # 'weekly', 'monthly', 'yearly'
    
    def __repr__(self):
        return f'<Transaction {self.description}: {self.amount}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'amount': float(self.amount),
            'description': self.description,
            'transaction_type': self.transaction_type,
            'date': self.date.strftime('%Y-%m-%d'),
            'category': self.category.name if self.category else None,
            'notes': self.notes,
            'is_recurring': self.is_recurring
        }

class Budget(db.Model):
    """Monthly budget plans"""
    id = db.Column(db.Integer, primary_key=True)
    month = db.Column(db.Integer, nullable=False)  # 1-12
    year = db.Column(db.Integer, nullable=False)
    total_budget = db.Column(db.Numeric(10, 2), nullable=False)
    category_budgets = db.Column(db.Text)  # JSON string of category allocations
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Foreign keys
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    
    # Additional fields
    notes = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    
    def __repr__(self):
        return f'<Budget {self.month}/{self.year}: {self.total_budget}>'
    
    def get_category_budgets(self):
        """Parse category budgets from JSON"""
        if self.category_budgets:
            return json.loads(self.category_budgets)
        return {}
    
    def set_category_budgets(self, budgets_dict):
        """Set category budgets as JSON"""
        self.category_budgets = json.dumps(budgets_dict)
    
    def to_dict(self):
        return {
            'id': self.id,
            'month': self.month,
            'year': self.year,
            'total_budget': float(self.total_budget),
            'category_budgets': self.get_category_budgets(),
            'notes': self.notes,
            'is_active': self.is_active
        }

class SavingsGoal(db.Model):
    """Savings goals and targets"""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    target_amount = db.Column(db.Numeric(10, 2), nullable=False)
    current_amount = db.Column(db.Numeric(10, 2), default=0)
    target_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Foreign keys
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    
    # Additional fields
    priority = db.Column(db.String(10), default='medium')  # 'low', 'medium', 'high'
    is_completed = db.Column(db.Boolean, default=False)
    
    def __repr__(self):
        return f'<SavingsGoal {self.title}: {self.current_amount}/{self.target_amount}>'
    
    @property
    def progress_percentage(self):
        """Calculate progress percentage"""
        if self.target_amount > 0:
            return min((float(self.current_amount) / float(self.target_amount)) * 100, 100)
        return 0
    
    @property
    def days_remaining(self):
        """Calculate days remaining to target date"""
        if self.target_date:
            delta = self.target_date - datetime.now().date()
            return delta.days if delta.days > 0 else 0
        return None
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'target_amount': float(self.target_amount),
            'current_amount': float(self.current_amount),
            'target_date': self.target_date.strftime('%Y-%m-%d') if self.target_date else None,
            'priority': self.priority,
            'is_completed': self.is_completed,
            'progress_percentage': self.progress_percentage,
            'days_remaining': self.days_remaining
        }

class FinancialInsight(db.Model):
    """Store AI-generated insights for caching"""
    id = db.Column(db.Integer, primary_key=True)
    insight_type = db.Column(db.String(50), nullable=False)  # 'spending_pattern', 'savings_tip', etc.
    content = db.Column(db.Text, nullable=False)
    relevance_score = db.Column(db.Float, default=0.5)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime)
    
    # Foreign keys
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    
    def __repr__(self):
        return f'<FinancialInsight {self.insight_type}>'
    
    def is_expired(self):
        """Check if insight has expired"""
        if self.expires_at:
            return datetime.utcnow() > self.expires_at
        return False
    
    def to_dict(self):
        return {
            'id': self.id,
            'insight_type': self.insight_type,
            'content': self.content,
            'relevance_score': self.relevance_score,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'is_expired': self.is_expired()
        }

# Utility functions for database operations
def get_monthly_summary(year, month):
    """Get financial summary for a specific month"""
    month_start = datetime(year, month, 1).date()
    if month == 12:
        month_end = datetime(year + 1, 1, 1).date()
    else:
        month_end = datetime(year, month + 1, 1).date()
    
    income = db.session.query(db.func.sum(Transaction.amount)).filter(
        Transaction.transaction_type == 'income',
        Transaction.date >= month_start,
        Transaction.date < month_end
    ).scalar() or 0
    
    expenses = db.session.query(db.func.sum(Transaction.amount)).filter(
        Transaction.transaction_type == 'expense',
        Transaction.date >= month_start,
        Transaction.date < month_end
    ).scalar() or 0
    
    return {
        'income': float(income),
        'expenses': float(expenses),
        'net': float(income - expenses),
        'month': month,
        'year': year
    }

def get_category_spending_trend(category_id, days=30):
    """Get spending trend for a specific category"""
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=days)
    
    daily_spending = db.session.query(
        Transaction.date,
        db.func.sum(Transaction.amount).label('total')
    ).filter(
        Transaction.category_id == category_id,
        Transaction.transaction_type == 'expense',
        Transaction.date >= start_date,
        Transaction.date <= end_date
    ).group_by(Transaction.date).all()
    
    return [{'date': date.strftime('%Y-%m-%d'), 'amount': float(total)} for date, total in daily_spending]