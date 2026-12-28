from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.transactions import transactions_bp
from routes.categories import categories_bp
from routes.income import income_bp
from routes.expenses import expenses_bp
from routes.budgets import budgets_bp
from routes.predictions import predictions_bp
from routes.goals import goals_bp
from routes.recurring import recurring_bp
from routes.debts import debts_bp
from routes.analytics import analytics_bp
from routes.calendar import calendar_bp
from routes.notifications import notifications_bp
from routes.admin import admin_bp
from routes.settings import settings_bp
from routes.investments import investments_bp
from routes.subscriptions import subscriptions_bp

ALL_BLUEPRINTS = [
    auth_bp,
    dashboard_bp,
    transactions_bp,
    categories_bp,
    income_bp,
    expenses_bp,
    budgets_bp,
    predictions_bp,
    goals_bp,
    recurring_bp,
    debts_bp,
    analytics_bp,
    calendar_bp,
    notifications_bp,
    admin_bp,
    settings_bp,
    investments_bp,
    subscriptions_bp,
]
