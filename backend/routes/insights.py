from flask import Blueprint, g, jsonify
from services.insights_service import generate_financial_insights
from utils.auth_decorators import login_required

insights_bp = Blueprint("insights", __name__, url_prefix="/api/insights")


@insights_bp.get("")
@login_required
def get_insights():
    return jsonify(generate_financial_insights(g.current_user.id)), 200
