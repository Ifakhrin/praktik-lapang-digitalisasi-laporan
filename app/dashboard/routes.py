from datetime import date
from flask import Blueprint, render_template, session, redirect, url_for
from app.dashboard.services import get_dashboard_data

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/', methods=['GET'])
@dashboard_bp.route('/dashboard', methods=['GET'])
@dashboard_bp.route('/dashboard/<report_date>', methods=['GET'])
def index(report_date=None):
    if not report_date:
        report_date = session.get('selected_date', date.today().strftime('%Y-%m-%d'))
    
    session['selected_date'] = report_date
    dashboard_data = get_dashboard_data(report_date)

    return render_template(
        'dashboard.html',
        dashboard=dashboard_data,
        selected_date=report_date,
        active_page='dashboard'
    )
