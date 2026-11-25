from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from .core import CATEGORIES

def short(minimum, maximum):
    return Annotated[str, StringConstraints(strip_whitespace=True,min_length=minimum,max_length=maximum)]

class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")

class Login(Input):
    email: Annotated[str, StringConstraints(strip_whitespace=True, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]
    password: str = Field(min_length=1,max_length=128)

class Signup(Login):
    password: str = Field(min_length=12,max_length=128)
    name: short(2,80)
    university: int
    phone: str = Field(default="",pattern=r"^(?:[1-9][0-9]{7,14})?$")
    role: Literal["comprador","vendedor"]
    accepted: Literal[True]

    @model_validator(mode="after")
    def seller_phone(self):
        if self.role=="vendedor" and not self.phone:
            raise ValueError("El vendedor necesita WhatsApp con indicativo.")
        return self

class Avatar(Input):
    photo: str = Field(min_length=1, max_length=2800000)

class ForgotPassword(Input):
    email: Annotated[str, StringConstraints(strip_whitespace=True, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]

class ResetPassword(Input):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=12, max_length=128)

class Offer(Input):
    title: short(2,100)
    description: short(5,1200)
    price: int = Field(ge=0,le=999999999)
    category: short(1,40)
    subject: short(0,100) = ""
    mode: Literal["","Virtual","Presencial","Mixta"] = ""
    unit: Literal["","hora","sesión","servicio"] = ""
    stock: bool
    photo: str = Field(default="", max_length=2800000)

    @model_validator(mode="after")
    def fields(self):
        if self.category not in CATEGORIES:
            raise ValueError("Categoría no válida.")
        if self.category in CATEGORIES[-2:]:
            if not all((self.subject,self.mode,self.unit)):
                raise ValueError("Completa materia, modalidad y unidad de tarifa.")
        else:
            self.subject=self.mode=self.unit=""
        return self

class Status(Input):
    field: Literal["stock","paused"]
    value: bool

class Favorite(Input):
    value: bool

class Review(Input):
    stars: int = Field(ge=1,le=5)
    body: short(3,500)

class Report(Input):
    reason: short(5,500)

class Decision(Input):
    decision: Literal["ocultar","descartar"]

class University(Input):
    name: short(3,100)
    city: short(2,80)
