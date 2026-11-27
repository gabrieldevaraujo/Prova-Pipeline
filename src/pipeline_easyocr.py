import cv2
import easyocr

from segmentacao import extrair_placa, preprocessar
from utils import ALFABETO, listar_imagens, limpar, corrigir_formato, escolher_melhor, salvar_resultados


def ler_easyocr(leitor, img):
    resultados = leitor.readtext(img, detail=1, allowlist=ALFABETO)
    if not resultados:
        return "", 0.0
    # junta os pedacos da esquerda pra direita
    resultados.sort(key=lambda r: min(p[0] for p in r[0]))
    texto = "".join(r[1] for r in resultados)
    conf = sum(r[2] for r in resultados) / len(resultados)
    return limpar(texto), conf


def main():
    # primeira execucao baixa os pesos do modelo
    leitor = easyocr.Reader(["en"], gpu=False, verbose=False)
    finais, todas = [], []
    for caminho in listar_imagens():
        img = cv2.imread(str(caminho))
        _, placa, roi = extrair_placa(img)
        if roi is None:
            print(caminho.name, "-> placa nao encontrada")
            finais.append((caminho.name, ("nenhuma", "", 0.0)))
            continue

        leituras = []
        for variante, imagem in preprocessar(roi).items():
            texto, conf = ler_easyocr(leitor, imagem)
            leituras.append((variante, texto, conf))
            todas.append((caminho.name, variante, texto, conf))

        melhor = escolher_melhor(leituras)
        finais.append((caminho.name, melhor))
        print(f"{caminho.name:7} {melhor[1]:10} -> {corrigir_formato(melhor[1]):8} ({melhor[0]}, {melhor[2]:.2f})")

    salvar_resultados("easyocr", finais, todas)


if __name__ == "__main__":
    main()
