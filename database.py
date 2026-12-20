from datetime import datetime, timezone
import json
import os
from urllib.parse import quote_plus

from dotenv import load_dotenv
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "3306")
    user = quote_plus(os.getenv("DB_USER", "root"))
    password = quote_plus(os.getenv("DB_PASSWORD", ""))
    db_name = os.getenv("DB_NAME", "api_t_student")
    DATABASE_URL = f"mysql+pymysql://{user}:{password}@{host}:{port}/{db_name}"

connect_args = {}
if os.getenv("DB_SSL", "false").lower() in ("1", "true", "yes", "required"):
    connect_args["ssl"] = {}

engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(100), nullable=False)
    rol = Column(String(20), nullable=False, default="usuario")


class Analisis(Base):
    __tablename__ = "analisis"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False, index=True)
    tipo_prueba = Column(String(30), nullable=False)
    fecha_hora = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    parametros_json = Column(Text, nullable=False)
    resultados_json = Column(Text, nullable=False)


def init_db():
    Base.metadata.create_all(bind=engine)


def guardar_analisis(usuario_id: int, tipo_prueba: str, parametros: dict, resultados: dict) -> int:
    db = SessionLocal()
    try:
        item = Analisis(
            usuario_id=usuario_id,
            tipo_prueba=tipo_prueba,
            parametros_json=json.dumps(parametros, ensure_ascii=False),
            resultados_json=json.dumps(resultados, ensure_ascii=False),
        )
        db.add(item)
        db.commit()
        db.refresh(item)
        return item.id
    finally:
        db.close()
