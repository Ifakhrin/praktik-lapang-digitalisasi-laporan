from datetime import date
from flask import Blueprint, render_template, request, session, redirect, url_for, abort
from flask_login import login_required, current_user
from app.dashboard.services import get_dashboard_data, get_target_vs_realisation_data

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/', methods=['GET'])
@dashboard_bp.route('/dashboard', methods=['GET'])
@dashboard_bp.route('/dashboard/<report_date>', methods=['GET'])
@login_required
def index(report_date=None):
    if not report_date:
        report_date = (
            request.args.get('report_date')
            or session.get(
                'selected_date',
                date.today().strftime('%Y-%m-%d')
            )
        )

    session['selected_date'] = report_date

    period = request.args.get('period', 'today')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    unit_id = request.args.get('unit_id')

    # Pembatasan akses berdasarkan role
    is_sgp = (
        current_user.is_authenticated
        and getattr(current_user, 'role', None) == 'SGP'
    )

    unit_id_filter = None

    if is_sgp:
        unit_id_filter = current_user.unit_id

        if unit_id_filter is None:
            abort(403)

        # Abaikan pilihan unit dari URL untuk SGP
        unit_id = unit_id_filter

    dashboard_data = get_dashboard_data(
        report_date,
        unit_id_filter=unit_id_filter
    )

    tvr_data = get_target_vs_realisation_data(
        period=period,
        report_date_str=report_date,
        start_date_str=start_date,
        end_date_str=end_date,
        selected_unit_id=unit_id,
        unit_id_filter=unit_id_filter
    )

    return render_template(
        'dashboard.html',
        dashboard=dashboard_data,
        tvr=tvr_data,
        selected_date=report_date,
        active_page='dashboard'
    )
