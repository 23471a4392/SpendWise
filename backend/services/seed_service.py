import json
from extensions import db
from models.finance import Category
from models.system import AppSetting
from models.user import User

DEFAULT_EXPENSE_CATEGORIES = [
    ("Housing", ["Rent", "Mortgage", "Maintenance", "Property Tax"], "home", "#D4AF37"),
    ("Utilities", ["Electricity", "Water", "Internet", "Mobile", "Gas"], "zap", "#10B981"),
    ("Food & Dining", ["Groceries", "Restaurants", "Coffee", "Delivery"], "utensils", "#34D399"),
    ("Transportation", ["Fuel", "Public Transit", "Ride Share", "Parking", "Insurance"], "car", "#C5A059"),
    ("Healthcare", ["Pharmacy", "Doctor", "Dental", "Health Insurance"], "heart-pulse", "#E07A5F"),
    ("Entertainment", ["Streaming", "Movies", "Games", "Events"], "film", "#A3B18A"),
    ("Shopping", ["Clothing", "Electronics", "Home Goods", "Personal Care"], "shopping-bag", "#E5C158"),
    ("Education", ["Courses", "Books", "Tuition", "Software"], "book-open", "#81B29A"),
    ("Debt & EMI", ["Loan EMI", "Credit Card Payment", "Interest"], "landmark", "#D97757"),
    ("Miscellaneous", ["Gifts", "Donations", "Travel", "Other"], "layers", "#9CA69E"),
]

DEFAULT_INCOME_CATEGORIES = [
    ("Salary", ["Base Pay", "Bonus", "Overtime", "Allowance"], "briefcase", "#10B981"),
    ("Freelancing", ["Client Project", "Retainer", "Consulting"], "laptop", "#34D399"),
    ("Business", ["Sales", "Service Revenue", "Commission"], "building-2", "#D4AF37"),
    ("Investments", ["Dividends", "Interest", "Capital Gains", "Rental Income"], "trending-up", "#C5A059"),
    ("Other", ["Refund", "Cashback", "Gift", "Misc Income"], "coins", "#81B29A"),
]

DEFAULT_APP_SETTINGS = [
    ("registration_enabled", "true", "Allow new user registrations"),
    ("default_currency", "USD", "Default currency for new user accounts"),
    ("budget_alert_thresholds", "75,90,100", "Budget utilization percentage alert thresholds"),
    ("platform_notice", "", "Optional platform-wide notice shown to users"),
]


def seed_defaults(app) -> None:
    # Seed system categories if none exist
    existing_system = Category.query.filter_by(is_system=True).count()
    if existing_system == 0:
        for name, subs, icon, color in DEFAULT_EXPENSE_CATEGORIES:
            cat = Category(
                user_id=None,
                name=name,
                type="expense",
                icon=icon,
                color=color,
                is_system=True,
            )
            cat.set_subcategories(subs)
            db.session.add(cat)

        for name, subs, icon, color in DEFAULT_INCOME_CATEGORIES:
            cat = Category(
                user_id=None,
                name=name,
                type="income",
                icon=icon,
                color=color,
                is_system=True,
            )
            cat.set_subcategories(subs)
            db.session.add(cat)

    # Seed app settings
    for key, value, desc in DEFAULT_APP_SETTINGS:
        if not AppSetting.query.filter_by(key=key).first():
            db.session.add(AppSetting(key=key, value=value, description=desc))

    # Seed default admin if configured and missing
    if app.config.get("SEED_DEMO_ADMIN"):
        admin_email = app.config.get("ADMIN_EMAIL", "admin@spendwise.local").lower()
        existing_admin = User.query.filter_by(email=admin_email).first()
        if not existing_admin:
            admin_user = User(
                full_name="SpendWise Administrator",
                email=admin_email,
                role="admin",
                status="active",
                currency="USD",
                date_format="YYYY-MM-DD",
                theme_preference="charcoal-emerald",
            )
            admin_user.set_password(app.config.get("ADMIN_PASSWORD", "Admin@SpendWise2026"))
            db.session.add(admin_user)

    db.session.commit()


def get_app_setting(key: str, default: str = "") -> str:
    setting = AppSetting.query.filter_by(key=key).first()
    return setting.value if setting else default
