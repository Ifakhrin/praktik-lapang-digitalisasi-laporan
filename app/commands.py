import click
from flask.cli import with_appcontext
from app.extensions import db
from app.models.unit import Unit

MASTER_UNITS = [
    {"code": "13301A", "official_name": "Bogor Kapten Muslihat 1", "display_order": 1},
    {"code": "13308A", "official_name": "Bogor Warung Jambu 1", "display_order": 2},
    {"code": "13315A", "official_name": "Bogor Pasar Anyar 1", "display_order": 3},
    {"code": "13316A", "official_name": "Bogor Ciluar 1", "display_order": 4},
    {"code": "13317A", "official_name": "Bogor Soleh Iskandar 1", "display_order": 5},
    {"code": "13382A", "official_name": "Bogor Bojong Gede 1", "display_order": 6},
    {"code": "13392A", "official_name": "Bogor Karadenan 1", "display_order": 7},
]

@click.command('seed-units')
@with_appcontext
def seed_units_command():
    """Mengisi database dengan 7 master unit Micro Banking Cluster Bogor 2."""
    added_count = 0
    updated_count = 0
    for unit_data in MASTER_UNITS:
        unit = Unit.query.filter_by(code=unit_data["code"]).first()
        if not unit:
            unit = Unit(
                code=unit_data["code"],
                official_name=unit_data["official_name"],
                display_order=unit_data["display_order"],
                is_active=True
            )
            db.session.add(unit)
            added_count += 1
        else:
            unit.official_name = unit_data["official_name"]
            unit.display_order = unit_data["display_order"]
            unit.is_active = True
            updated_count += 1

    db.session.commit()
    click.echo(f"Berhasil seeding unit: {added_count} ditambahkan, {updated_count} diperbarui.")

@click.command('seed-demo-users')
@click.option('--password', envvar='DEMO_PASSWORD', default=None, help='Password untuk semua akun demo. Jika tidak diisi via flag atau env DEMO_PASSWORD, Anda akan diminta memasukkannya.')
@with_appcontext
def seed_demo_users_command(password):
    """Membuat akun demo operasional (SGP, CAO, MBCM) secara aman tanpa password hardcoded."""
    from app.models.user import User
    import os

    if not password:
        env_pwd = os.environ.get('DEMO_PASSWORD')
        if env_pwd:
            password = env_pwd
        else:
            password = click.prompt("Masukkan password untuk akun demo", hide_input=True, confirmation_prompt=True)

    if len(password) < 6:
        click.echo("Error: Password minimal 6 karakter.")
        return

    # 1. Pastikan unit sudah ada
    muslihat = Unit.query.filter_by(code="13301A").first()
    jambu = Unit.query.filter_by(code="13308A").first()

    if not muslihat or not jambu:
        click.echo("Error: Master units belum di-seed. Jalankan `flask seed-units` terlebih dahulu.")
        return

    demo_users = [
        {
            "username": "sgp_muslihat",
            "full_name": "SGP Bogor Kapten Muslihat 1",
            "role": "SGP",
            "unit_id": muslihat.id
        },
        {
            "username": "sgp_jambu",
            "full_name": "SGP Bogor Warung Jambu 1",
            "role": "SGP",
            "unit_id": jambu.id
        },
        {
            "username": "cao_cluster",
            "full_name": "Cluster Administration Officer Bogor 2",
            "role": "CAO",
            "unit_id": None
        },
        {
            "username": "mbcm_cluster",
            "full_name": "Micro Banking Cluster Manager Bogor 2",
            "role": "MBCM",
            "unit_id": None
        }
    ]

    created = 0
    updated = 0
    for u_info in demo_users:
        user = User.query.filter_by(username=u_info["username"]).first()
        if not user:
            user = User(
                username=u_info["username"],
                full_name=u_info["full_name"],
                role=u_info["role"],
                unit_id=u_info["unit_id"],
                is_active=True
            )
            user.set_password(password)
            db.session.add(user)
            created += 1
        else:
            user.full_name = u_info["full_name"]
            user.role = u_info["role"]
            user.unit_id = u_info["unit_id"]
            user.is_active = True
            user.set_password(password)
            updated += 1

    db.session.commit()
    click.echo(f"Berhasil seeding demo users: {created} dibuat, {updated} diperbarui.")
    click.echo("Akun yang tersedia: sgp_muslihat (SGP), sgp_jambu (SGP), cao_cluster (CAO), mbcm_cluster (MBCM)")

@click.command('create-user')
@click.option('--username', prompt=True, help='Username unik')
@click.option('--role', type=click.Choice(['SGP', 'CAO', 'MBCM'], case_sensitive=False), prompt=True, help='Role pengguna')
@click.option('--unit-code', default='', help='Kode unit (wajib untuk role SGP, misal: 13301A)')
@click.option('--full-name', default='', help='Nama lengkap')
@click.password_option(help='Password akun')
@with_appcontext
def create_user_command(username, role, unit_code, full_name, password):
    """Membuat pengguna baru secara manual via CLI."""
    from app.models.user import User

    role = role.upper()
    unit_id = None
    if role == 'SGP':
        if not unit_code:
            unit_code = click.prompt("Kode unit (wajib untuk SGP, contoh 13301A)")
        unit = Unit.query.filter_by(code=unit_code.strip()).first()
        if not unit:
            click.echo(f"Error: Unit dengan kode '{unit_code}' tidak ditemukan.")
            return
        unit_id = unit.id

    existing = User.query.filter_by(username=username.strip()).first()
    if existing:
        click.echo(f"Error: Username '{username}' sudah terdaftar.")
        return

    user = User(
        username=username.strip(),
        full_name=full_name.strip() or username.strip(),
        role=role,
        unit_id=unit_id,
        is_active=True
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    click.echo(f"Berhasil membuat pengguna: {user.username} [{user.role}]")
