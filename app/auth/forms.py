from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import DataRequired

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(message='Username wajib diisi.')])
    password = PasswordField('Password', validators=[DataRequired(message='Password wajib diisi.')])
    remember_me = BooleanField('Ingat saya di perangkat ini')
    submit = SubmitField('Masuk ke Sistem')
