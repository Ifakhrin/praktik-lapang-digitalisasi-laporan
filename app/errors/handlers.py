from flask import render_template

def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('base.html', error_message="Halaman tidak ditemukan (404)."), 404

    @app.errorhandler(500)
    def internal_error(error):
        return render_template('base.html', error_message="Terjadi kesalahan internal server (500)."), 500
