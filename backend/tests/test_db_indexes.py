from sqlalchemy import inspect
from extensions import db


def test_composite_database_indexes_present(app):
    with app.app_context():
        inspector = inspect(db.engine)
        tx_indexes = {idx["name"] for idx in inspector.get_indexes("transactions")}
        assert "ix_tx_user_date" in tx_indexes
        assert "ix_tx_user_type_cat" in tx_indexes

        budget_indexes = {idx["name"] for idx in inspector.get_indexes("budgets")}
        assert "ix_budget_user_ym" in budget_indexes

        recurring_indexes = {idx["name"] for idx in inspector.get_indexes("recurring_payments")}
        assert "ix_recurring_user_active_due" in recurring_indexes

        loan_indexes = {idx["name"] for idx in inspector.get_indexes("loans")}
        assert "ix_loan_user_status" in loan_indexes
