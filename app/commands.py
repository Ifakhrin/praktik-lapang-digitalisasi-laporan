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
