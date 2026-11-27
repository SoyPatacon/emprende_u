"""Contratos de entrada de la API: tipos, límites y reglas entre campos."""
# Annotated añade restricciones a un tipo y Literal limita los valores permitidos.
from typing import Annotated, Literal
# Pydantic valida los JSON antes de que las rutas ejecuten la lógica de negocio.
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from .core import CATEGORIES

def short(minimum, maximum):
    # Reutiliza limpieza de espacios y límites de longitud para textos de formularios.
    return Annotated[str, StringConstraints(strip_whitespace=True,min_length=minimum,max_length=maximum)]

class Input(BaseModel):
    # Un campo no declarado es un error: el cliente no puede enviar roles o estados extra.
    model_config = ConfigDict(extra="forbid")

class Login(Input):
    # Esta expresión comprueba formato básico, no la existencia real del buzón.
    email: Annotated[str, StringConstraints(strip_whitespace=True, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]
    password: str = Field(min_length=1,max_length=128)

class Signup(Login):
    # El registro exige más longitud que el acceso para crear contraseñas nuevas.
    password: str = Field(min_length=12,max_length=128)
    name: short(2,80)
    university: int
    phone: str = Field(default="",pattern=r"^(?:[1-9][0-9]{7,14})?$")
    role: Literal["comprador","vendedor"]  # Administración no se crea desde el registro público.
    accepted: Literal[True]
    confirm: str = Field(min_length=12,max_length=128)

    @model_validator(mode="after")
    def seller_phone(self):
        if self.password != self.confirm:
            raise ValueError("Las contraseñas no coinciden.")
        # El WhatsApp es obligatorio solo cuando se registra un vendedor.
        if self.role=="vendedor" and not self.phone:
            raise ValueError("El vendedor necesita WhatsApp con indicativo.")
        return self

class Avatar(Input):
    # Se recibe base64; core.photo comprueba después que represente una imagen válida.
    photo: str = Field(min_length=1, max_length=2800000)

class ForgotPassword(Input):
    # Solicitar recuperación necesita el correo, pero no revela si la cuenta existe.
    email: Annotated[str, StringConstraints(strip_whitespace=True, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]

class ResetPassword(Input):
    # El token prueba posesión del enlace; de la contraseña se guarda un hash, no texto recuperable.
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=12, max_length=128)

class Offer(Input):
    request_id: str = Field(default="", pattern=r"^[a-zA-Z0-9-]{0,64}$")
    # Los precios son enteros en pesos colombianos, no cantidades con decimales.
    title: short(2,100)
    description: short(5,1200)
    price: int = Field(ge=0,le=999999999)
    category: short(1,40)
    subject: short(0,100) = ""
    mode: Literal["","Virtual","Presencial","Mixta"] = ""
    unit: Literal["","hora","sesión","servicio"] = ""
    stock: bool
    photo: str = Field(default="", max_length=2800000)  # Vacío al editar conserva la foto anterior.

    @model_validator(mode="after")
    def fields(self):
        # La categoría determina si son necesarios materia, modalidad y unidad de tarifa.
        if self.category not in CATEGORIES:
            raise ValueError("Categoría no válida.")
        if self.category in CATEGORIES[-2:]:
            if not all((self.subject,self.mode,self.unit)):
                raise ValueError("Completa materia, modalidad y unidad de tarifa.")
        else:
            # Una publicación no académica no conserva campos académicos ocultos del formulario.
            self.subject=self.mode=self.unit=""
        return self

class Status(Input):
    # Solo estas dos columnas pueden cambiar mediante la actualización parcial pública.
    field: Literal["stock","paused"]
    value: bool

class Favorite(Input):
    # El estado final explícito permite repetir una petición sin alternarlo por accidente.
    value: bool

class Review(Input):
    # Se utiliza una escala cerrada de una a cinco estrellas.
    stars: int = Field(ge=1,le=5)
    body: short(3,500)

class Report(Input):
    # Un reporte incluye un motivo que posteriormente revisará administración.
    reason: short(5,500)

class Decision(Input):
    # No se aceptan nombres de estados arbitrarios enviados por el cliente.
    decision: Literal["ocultar","descartar"]

class University(Input):
    # Los mismos límites se aplican a universidades añadidas desde administración.
    name: short(3,100)
    city: short(2,80)
