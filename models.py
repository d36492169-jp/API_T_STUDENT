from typing import List, Literal
from pydantic import BaseModel, Field, model_validator


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=30)
    password: str = Field(..., min_length=4, max_length=100)
    rol: Literal["admin", "usuario"] = "usuario"


class TStudentRequest(BaseModel):
    tipo_prueba: Literal["independientes", "dependientes"] = Field(
        ..., description="Tipo de prueba t: 'independientes' o 'dependientes'"
    )
    muestra_1: List[float] = Field(
        ..., min_length=2, description="Mínimo 2 valores numéricos"
    )
    muestra_2: List[float] = Field(
        ..., min_length=2, description="Mínimo 2 valores numéricos"
    )
    alfa: float = Field(
        default=0.05, gt=0.0, lt=1.0, description="Nivel de significancia (0 < alfa < 1)"
    )
    varianzas_iguales: bool = Field(
        default=True, description="Solo aplica a muestras independientes (True=Student, False=Welch)"
    )
    cola: Literal["two-sided", "less", "greater"] = Field(
        default="two-sided", description="Hipótesis alternativa: 'two-sided', 'less' o 'greater'"
    )

    @model_validator(mode="after")
    def validar_muestras(self):
        if self.tipo_prueba == "dependientes" and len(self.muestra_1) != len(self.muestra_2):
            raise ValueError(
                "Para muestras dependientes (pareadas), muestra_1 y muestra_2 deben tener la misma cantidad de observaciones."
            )
        return self
