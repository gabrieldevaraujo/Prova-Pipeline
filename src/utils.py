import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATASET = RAIZ / "dataset"
RESULTADOS = RAIZ / "resultados"

ALFABETO = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
PADRAO_MERCOSUL = re.compile(r"^[A-Z]{3}[0-9][A-Z][0-9]{2}$")

# confusoes comuns do OCR entre letra e numero
PARA_LETRA = {"0": "O", "1": "I", "2": "Z", "4": "A", "5": "S", "6": "G", "7": "T", "8": "B"}
PARA_NUMERO = {v: k for k, v in PARA_LETRA.items()}
PARA_NUMERO.update({"Q": "0", "D": "0", "U": "0", "L": "1", "J": "1"})


def listar_imagens():
    return sorted(DATASET.glob("*.JPG"), key=lambda f: int(f.stem))


def limpar(texto):
    return re.sub(r"[^A-Z0-9]", "", texto.upper())


def corrigir_formato(texto):
    """Aplica o formato Mercosul LLLNLNN trocando letra<->numero por posicao."""
    if len(texto) > 7:
        texto = texto[:7]
    if len(texto) != 7:
        return texto
    saida = ""
    for i, c in enumerate(texto):
        if i in (3, 5, 6):
            saida += PARA_NUMERO.get(c, c)
        else:
            saida += PARA_LETRA.get(c, c)
    return saida


def formato_valido(texto):
    return bool(PADRAO_MERCOSUL.fullmatch(texto))


def escolher_melhor(leituras):
    """leituras: lista de (variante, texto, confianca). Prioriza formato valido, depois confianca."""
    return max(leituras, key=lambda l: (formato_valido(corrigir_formato(l[1])), len(l[1]) == 7, l[2]))


def salvar_resultados(nome, finais, todas):
    pasta = RESULTADOS / nome
    pasta.mkdir(parents=True, exist_ok=True)
    with open(pasta / f"resultados_{nome}.txt", "w", encoding="utf-8") as f:
        f.write("imagem;texto_bruto;texto_corrigido;formato_valido;variante;confianca\n")
        for img, (variante, texto, conf) in finais:
            corr = corrigir_formato(texto)
            f.write(f"{img};{texto};{corr};{formato_valido(corr)};{variante};{conf:.2f}\n")
    with open(pasta / f"resultados_{nome}_variantes.txt", "w", encoding="utf-8") as f:
        f.write("imagem;variante;texto_bruto;confianca\n")
        for img, variante, texto, conf in todas:
            f.write(f"{img};{variante};{texto};{conf:.2f}\n")
    print("Resultados salvos em", pasta)
