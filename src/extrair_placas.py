import cv2
import numpy as np

from segmentacao import detectar_placa, retificar, regiao_caracteres, caixas_caracteres, preprocessar
from utils import listar_imagens, RESULTADOS

# salva as imagens de cada etapa da segmentacao pra conferir


def main():
    pasta = RESULTADOS / "placas"
    pasta.mkdir(parents=True, exist_ok=True)
    for caminho in listar_imagens():
        img = cv2.imread(str(caminho))
        cantos, metodo = detectar_placa(img)
        if cantos is None:
            print(caminho.name, "-> placa nao encontrada")
            continue
        n = caminho.stem

        marcada = img.copy()
        cv2.polylines(marcada, [cantos.astype(np.int32)], True, (0, 255, 0), 3)
        cv2.imwrite(str(pasta / f"{n}_1_deteccao.jpg"), marcada)

        placa = retificar(img, cantos)
        cv2.imwrite(str(pasta / f"{n}_2_placa.png"), placa)

        caixas = placa.copy()
        for x, y, w, h in caixas_caracteres(placa):
            cv2.rectangle(caixas, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv2.imwrite(str(pasta / f"{n}_3_caracteres.png"), caixas)

        roi = regiao_caracteres(placa)
        cv2.imwrite(str(pasta / f"{n}_4_roi.png"), roi)

        # todas as variantes empilhadas numa imagem so
        variantes = [cv2.resize(v, (500, 110)) for v in preprocessar(roi).values()]
        cv2.imwrite(str(pasta / f"{n}_5_preprocessamento.png"), np.vstack(variantes))
        print(caminho.name, "->", metodo)
    print("Imagens salvas em", pasta)


if __name__ == "__main__":
    main()
