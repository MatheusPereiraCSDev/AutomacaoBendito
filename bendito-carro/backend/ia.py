import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

MODELO = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)


INSTRUCOES = """
Crie um descritivo de veículo para grupos de repasse no WhatsApp,
seguindo RIGOROSAMENTE o padrão abaixo.

REGRAS DE ESTRUTURA:

1. TÍTULO
Somente BENDITO CARRO em letras maiúsculas.
Na linha seguinte:
BENDITO CARRO – Repasse Abençoado!

2. IDENTIFICAÇÃO DO VEÍCULO
Uma linha com:
MODELO | ANO | CÂMBIO | COMBUSTÍVEL

Na linha seguinte:
KM | Cor e principais destaques, quando informados.

3. BLOCO FINANCEIRO
INVESTIMENTO: utilizar exatamente o preço final recebido do sistema.
FIPE: utilizar o valor informado.
OPORTUNIDADE: apresentar a diferença entre investimento e FIPE,
com a porcentagem correspondente, quando esses dados estiverem disponíveis.

Não inventar, modificar ou recalcular valores financeiros.
Não apresentar desconto quando o investimento superar a FIPE.

4. INFORMAÇÕES / APONTAMENTOS
- Lista objetiva de 2 a 6 bullets.
- Corrigir erros de escrita e organizar as informações.
- Preservar defeitos, qualidades, quantidades e opcionais.
- Não inventar características.
- Pode utilizar "|" para compactar informações.

5. LOCALIZAÇÃO
Incluir somente se houver localização informada.
Formato: – Estado.

6. CTA
Entre em contato pelo WhatsApp para receber fotos,
vídeos e material completo do veículo!

7. CONTATOS FIXOS
IGOR – 11 99211-5002 | JACKSON – 11 98847-8891 | MIGUEL – 11 98563-1394

8. FRASE FINAL
BENDITO seja o dia em que você encontrou a gente!!!

REGRAS VISUAIS:
- Não usar emojis no título.
- Linguagem profissional, comercial e direta.
- Texto compacto, adequado para leitura em celular.
- Usar asteriscos para negrito no padrão WhatsApp.
- Não adicionar introduções ou explicações.
- Retornar somente o anúncio pronto para envio.
- Manter rigorosamente a estrutura definida.

EXEMPLO DE FORMATAÇÃO:

*BENDITO CARRO*

BENDITO CARRO – Repasse Abençoado!

*VOLKSWAGEN FOX 1.0 MI TOTAL FLEX | 2010/2011 | CÂMBIO A CONFIRMAR | FLEX*

KM NÃO INFORMADO | Cor vermelha

*INVESTIMENTO:* R$ 24.500,00
*FIPE:* R$ 30.837,00

*OPORTUNIDADE:* R$ 6.337,00 abaixo da FIPE (20,54% OFF)

*INFORMAÇÕES / APONTAMENTOS:*

- Motor, direção, suspensão, ar-condicionado, câmbio e embreagem bons
- 2 pneus bons
- 6 peças para fazer
- Para-choque dianteiro quebrado

Entre em contato pelo WhatsApp para receber fotos, vídeos e material completo do veículo!

IGOR – 11 99211-5002 | JACKSON – 11 98847-8891 | MIGUEL – 11 98563-1394

BENDITO seja o dia em que você encontrou a gente!!!
"""

def gerar_anuncio(texto_carro: str, preco_final: float) -> str:
    texto_completo = (
        f"{INSTRUCOES}\n\n"
        f"DADOS DO VEÍCULO:\n{texto_carro}\n\n"
        f"INVESTIMENTO CALCULADO PELO SISTEMA: "
        f"R$ {preco_final:,.2f}\n"
        "Utilize exatamente esse investimento no anúncio."
    )

    resposta = client.models.generate_content(
        model=MODELO,
        contents=texto_completo
    )

    if not resposta.text:
        raise ValueError("A IA não retornou um anúncio.")

    return resposta.text.strip()