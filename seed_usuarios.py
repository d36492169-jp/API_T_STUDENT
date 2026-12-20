from auth import hash_password
from database import SessionLocal, Usuario, init_db


def run_seed() -> None:
    init_db()

    usuarios_semilla = [
        {"username": "admin", "password": hash_password("admin123"), "rol": "admin"},
        {"username": "estudiante1", "password": hash_password("estudiante123"), "rol": "usuario"},
    ]

    db = SessionLocal()
    try:
        for item in usuarios_semilla:
            existente = db.query(Usuario).filter(Usuario.username == item["username"]).first()
            if existente:
                existente.password_hash = item["password"]
                existente.rol = item["rol"]
            else:
                db.add(
                    Usuario(
                        username=item["username"],
                        password_hash=item["password"],
                        rol=item["rol"],
                    )
                )
        db.commit()
        print("Usuarios actualizados correctamente con hashes bcrypt.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
