from flask import Blueprint, g, jsonify
from services.health_service import compute_financial_health_score
from utils.auth_decorators import login_required

health_score_bp = Blueprint("health_score", __name__, url_prefix="/api/health-score")


@health_score_bp.get("")
@login_required
def get_health_score():
    result = compute_financial_health_score(g.current_user.id)
    return jsonify(result), 200
