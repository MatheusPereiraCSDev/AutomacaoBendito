import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv()

MODELO = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
MODELO_RESERVA = os.getenv("GEMINI_MODEL_RESERVA")
MODELOS = [m for m in (MODELO, MODELO_RESERVA) if m]

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

EXEMPLOS = (Path(__file__).parent / "exemplos_anuncios.txt").read_text(encoding="utf-8")

INSTRUCOES = (
    "Você escreve anúncios de carros para um grupo de WhatsApp de repasse. "
    "Escreva exatamente no estilo dos exemplos abaixo: formato, emojis, tom e tamanho. "
    "Use somente as informações do texto do carro e não invente dados. "
    "No lugar do preço, escreva {PRECO} e nunca escreva outro valor em reais. "
    "Responda somente com o anúncio.\n\n"
    "EXEMPLOS:\n" + EXEMPLOS
)


def pedir_para_ia(modelo: str, texto_carro: str) -> str:
    resposta = client.models.generate_content(
        model=modelo,
        contents=texto_carro,
        config=types.GenerateContentConfig(system_instruction=INSTRUCOES),
    )
    return resposta.text.strip()


def gerar_anuncio(texto_carro: str, preco_final: float) -> str:
    ultimo_erro = None

    for modelo in MODELOS:
        for tentativa in range(3):
            try:
                texto = pedir_para_ia(modelo, texto_carro)
                preco = f"R$ {preco_final:,.0f}".replace(",", ".")
                return texto.replace("{PRECO}", preco)
            except errors.ServerError as erro:
                ultimo_erro = erro
                time.sleep(2 * (tentativa + 1))
            except errors.ClientError as erro:
                if erro.code == 404:
                    ultimo_erro = erro
                    break
                raise

    raise ultimo_erro