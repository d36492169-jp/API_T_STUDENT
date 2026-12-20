import json
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from auth import crear_token, get_current_user, hash_password, verificar_password
from database import Analisis, SessionLocal, Usuario, guardar_analisis, init_db
from models import TStudentRequest, UserCreate
from stats_service import ejecutar_t_student

BASE_DIR = Path(__file__).resolve().parent
app = FastAPI(title="API Prueba t de Student")


def _formatear_campo_validacion(loc: tuple | list) -> str:
    partes = [str(item) for item in loc if item not in ("body", "query", "path")]
    return ".".join(partes) if partes else "datos"


@app.on_event("startup")
def on_startup():
    try:
        init_db()
    except SQLAlchemyError as exc:
        raise RuntimeError(f"Error de conexión con la base de datos al iniciar: {exc}") from exc


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    detalle = exc.detail if isinstance(exc.detail, str) else "Error en la solicitud"
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "estado": "error",
            "mensaje": detalle,
            "errores": [{"campo": "general", "detalle": detalle}],
        },
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errores = [
        {
            "campo": _formatear_campo_validacion(err.get("loc", [])),
            "detalle": err.get("msg", "Dato inválido"),
        }
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "estado": "error",
            "mensaje": "Los datos enviados son incorrectos",
            "errores": errores,
        },
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "estado": "error",
            "mensaje": "Error de conexión o consulta con la base de datos",
            "errores": [{"campo": "base_datos", "detalle": "No se pudo completar la operación en la base de datos"}],
        },
    )


@app.get("/")
def servir_frontend():
    index_path = BASE_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"estado": "success", "mensaje": "API Prueba t de Student activa"}


@app.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    usuario = db.query(Usuario).filter(Usuario.username == form_data.username).first()
    if not usuario or not verificar_password(form_data.password, usuario.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales incorrectas")

    token = crear_token({"sub": usuario.username, "rol": usuario.rol})
    return {
        "estado": "success",
        "mensaje": "Inicio de sesión exitoso",
        "access_token": token,
        "token_type": "bearer",
        "rol": usuario.rol,
    }


@app.post("/analisis/t-student")
def analizar_t_student(
    datos: TStudentRequest,
    current_user: Usuario = Depends(get_current_user),
):
    try:
        resultados = ejecutar_t_student(
            tipo_prueba=datos.tipo_prueba,
            muestra_1=datos.muestra_1,
            muestra_2=datos.muestra_2,
            alfa=datos.alfa,
            varianzas_iguales=datos.varianzas_iguales,
            cola=datos.cola,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    analisis_id = guardar_analisis(
        usuario_id=current_user.id,
        tipo_prueba=datos.tipo_prueba,
        parametros=datos.model_dump(),
        resultados=resultados,
    )

    return {
        "estado": "success",
        "mensaje": "Análisis realizado correctamente",
        "id_registro": analisis_id,
        "tipo_prueba": datos.tipo_prueba,
        "resultados": resultados,
    }


@app.get("/analisis/historial")
def historial_analisis(
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.rol == "admin":
        registros = db.query(Analisis).order_by(Analisis.id.desc()).all()
    else:
        registros = (
            db.query(Analisis)
            .filter(Analisis.usuario_id == current_user.id)
            .order_by(Analisis.id.desc())
            .all()
        )

    items = [
        {
            "id_registro": r.id,
            "usuario_id": r.usuario_id,
            "tipo_prueba": r.tipo_prueba,
            "fecha_hora": r.fecha_hora.isoformat(),
            "parametros": json.loads(r.parametros_json),
            "resultados": json.loads(r.resultados_json),
        }
        for r in registros
    ]
    return {
        "estado": "success",
        "mensaje": "Historial consultado correctamente",
        "datos": items,
    }


@app.get("/admin/usuarios")
def listar_usuarios(
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.rol != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acceso restringido a administradores")

    usuarios = db.query(Usuario).order_by(Usuario.id.asc()).all()
    lista = [{"id": u.id, "username": u.username, "rol": u.rol} for u in usuarios]
    return {
        "estado": "success",
        "mensaje": "Usuarios listados correctamente",
        "datos": lista,
    }


@app.post("/admin/usuarios", status_code=status.HTTP_201_CREATED)
def crear_usuario(
    nuevo: UserCreate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.rol != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acceso restringido a administradores")

    existente = db.query(Usuario).filter(Usuario.username == nuevo.username).first()
    if existente:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El nombre de usuario ya existe")

    usuario = Usuario(
        username=nuevo.username,
        password_hash=hash_password(nuevo.password),
        rol=nuevo.rol,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return {
        "estado": "success",
        "mensaje": "Usuario creado correctamente",
        "datos": {"id": usuario.id, "username": usuario.username, "rol": usuario.rol},
    }


@app.delete("/admin/analisis/{analisis_id}")
def eliminar_analisis(
    analisis_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.rol != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acceso restringido a administradores")

    registro = db.query(Analisis).filter(Analisis.id == analisis_id).first()
    if not registro:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Análisis no encontrado")

    db.delete(registro)
    db.commit()
    return {
        "estado": "success",
        "mensaje": f"Análisis #{analisis_id} eliminado correctamente",
    }


