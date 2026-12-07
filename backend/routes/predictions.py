from flask import Blueprint, g, jsonify
from services.forecast_service import generate_expense_forecast
from utils.auth_decorators import login_required

predictions_bp = Blueprint("predictions", __name__, url_prefix="/api/predictions")


@predictions_bp.get("")
@login_required
def get_predictions():
    forecast = generate_expense_forecast(g.current_user.id)
    return jsonify(forecast), 200
