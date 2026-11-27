from collections import defaultdict

from utils import DATASET, RESULTADOS, corrigir_formato


def carregar_gabarito():
    gab = {}
    for linha in open(DATASET / "gabarito.txt", encoding="utf-8"):
        n, placa = linha.split()
        gab[f"{n}.JPG"] = placa
    return gab


def carregar(nome):
    finais = {}
    with open(RESULTADOS / nome / f"resultados_{nome}.txt", encoding="utf-8") as f:
        next(f)
        for linha in f:
            img, bruto, corr, *_ = linha.strip().split(";")
            finais[img] = (bruto, corr)
    variantes = defaultdict(dict)
    with open(RESULTADOS / nome / f"resultados_{nome}_variantes.txt", encoding="utf-8") as f:
        next(f)
        for linha in f:
            img, var, texto, _ = linha.strip().split(";")
            variantes[var][img] = texto
    return finais, variantes


def chars_certos(lido, certo):
    return sum(a == b for a, b in zip(lido, certo))


def main():
    gab = carregar_gabarito()
    total = len(gab)
    linhas = []

    def log(s=""):
        print(s)
        linhas.append(s)

    dados = {nome: carregar(nome) for nome in ("tesseract", "easyocr")}

    log("=== Placa a placa (texto corrigido) ===")
    log(f"{'imagem':8} {'gabarito':9} {'tesseract':10} {'easyocr':10}")
    for img, certo in gab.items():
        t = dados["tesseract"][0][img][1]
        e = dados["easyocr"][0][img][1]
        log(f"{img:8} {certo:9} {t:9}{'*' if t == certo else ' '} {e:9}{'*' if e == certo else ' '}")
    log("(* = placa inteira correta)")

    log("\n=== Resumo ===")
    for nome, (finais, variantes) in dados.items():
        brutas = sum(finais[i][0] == g for i, g in gab.items())
        corrigidas = sum(finais[i][1] == g for i, g in gab.items())
        chars = sum(chars_certos(finais[i][1], g) for i, g in gab.items())
        log(f"{nome}: placas certas (bruto) {brutas}/{total} | "
            f"placas certas (corrigido) {corrigidas}/{total} | "
            f"caracteres certos {chars}/{total * 7} ({100 * chars / (total * 7):.1f}%)")

    log("\n=== Acertos por pre-processamento (placas certas apos correcao) ===")
    for nome, (_, variantes) in dados.items():
        partes = []
        for var, textos in variantes.items():
            ac = sum(corrigir_formato(textos.get(i, "")) == g for i, g in gab.items())
            partes.append(f"{var}={ac}")
        log(f"{nome}: " + ", ".join(partes))

    with open(RESULTADOS / "comparacao.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")


if __name__ == "__main__":
    main()
