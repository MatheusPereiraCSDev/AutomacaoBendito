
from datetime import datetime

from pydantic import BaseModel, Field


class CarroCriar(BaseModel):
    modelo: str
    ano: int
    fornecedor: str
    preco_custo: float = Field(gt=0)
    margem: float = Field(default=0, ge=0)


class MargemAtualizar(BaseModel):
    margem: float = Field(ge=0)


class AnuncioPedido(BaseModel):
    texto_carro: str


class AnuncioGerar(BaseModel):
    informacoes: str = Field(min_length=10)
    margem: float = Field(ge=0)


class CarroResposta(BaseModel):
    id: int
    modelo: str
    ano: int
    fornecedor: str
    preco_custo: float
    margem: float
    preco_final: float
    texto_anuncio: str | None
    criado_em: datetime
    expira_em: datetime
    caminho_imagem: str | None

    model_config = {"from_attributes": True}
