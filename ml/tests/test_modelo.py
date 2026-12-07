"""Entradas, modelo de dos torres, exportación sin PyTorch, recomendación y métricas."""

import importlib.util
import re

import numpy as np
import pytest
import torch

from src.caracteristicas import (
    Vocabulario,
    caracteristicas_dinosaurios,
    columnas_cuestionario,
    columnas_dinosaurio,
    pesos_historia,
    quitar,
    vector_cuestionario,
)
from src.catalogo import RAIZ, cargar_catalogo
from src.entrenamiento import Datos, _tensores_historia
from src.metricas import ndcg, recall
from src.modelo import DIMENSION, DosTorres, contar_parametros, exportar_torre_usuario
from src.recomendar import recomendar


@pytest.fixture(scope="module")
def catalogo():
    return cargar_catalogo()


@pytest.fixture(scope="module")
def vocab(catalogo):
    return Vocabulario.de_catalogo(catalogo)


@pytest.fixture(scope="module")
def modelo(catalogo, vocab):
    torch.manual_seed(0)
    return DosTorres(
        caracteristicas_dinosaurios(catalogo, vocab), columnas_cuestionario(vocab)["respondio"].stop
    )


def _torre_python():
    ruta = RAIZ / "backend" / "app" / "recomendador" / "torre_usuario.py"
    spec = importlib.util.spec_from_file_location("torre_usuario", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_dimension_igual_a_la_del_backend():
    base = (RAIZ / "backend" / "app" / "models" / "base.py").read_text(encoding="utf-8")
    assert int(re.search(r"DIMENSION_EMBEDDING = (\d+)", base).group(1)) == DIMENSION == 64


def test_dieta_desconocida_es_su_propia_categoria_y_no_se_imputa(catalogo, vocab):
    x = caracteristicas_dinosaurios(catalogo, vocab)
    dieta = x[:, columnas_dinosaurio(vocab)["dieta"]]
    n = len(vocab.dietas)
    for d in catalogo.dinosaurios:
        categorias = dieta[d.indice, : n + 1]
        assert categorias.sum() == 1
        if d.dieta is None:
            assert categorias[n] == 1  # «desconocida»
        else:
            assert categorias[vocab.dietas.index(d.dieta)] == 1
    assert dieta[:, n].sum() == sum(d.dieta is None for d in catalogo.dinosaurios)


def test_cuestionario_ignora_valores_desconocidos(vocab):
    v = vector_cuestionario({"grupo": ["teropodo", "inventado"], "region": ["MX"]}, vocab)
    assert v.sum() == 2  # teropodo + «respondió»
    assert vector_cuestionario({}, vocab).sum() == 0


def test_historia_no_me_interesa_anula_lo_positivo():
    indice = {"A": 0, "B": 1, "C": 2}
    positivos, negativos = pesos_historia(
        [("A", "vista"), ("A", "me_gusta"), ("B", "vista"), ("B", "no_me_interesa"), ("C", "favorito")],
        indice,
    )
    assert positivos == {0: 4.0, 2: 5.0}
    assert negativos == {1}


def test_ablacion_quita_las_columnas_de_las_dos_torres(vocab):
    mascara_d, mascara_c = quitar(("dieta",), vocab)
    assert mascara_d[columnas_dinosaurio(vocab)["dieta"]].sum() == 0
    assert mascara_c[columnas_cuestionario(vocab)["dieta"]].sum() == 0
    assert mascara_d[columnas_dinosaurio(vocab)["grupo"]].all()
    with pytest.raises(ValueError):
        quitar(("tamano",), vocab)


def test_embeddings_normalizados_y_tamano_del_modelo(modelo, catalogo):
    with torch.no_grad():
        e = modelo.embeddings_dinosaurios()
    assert e.shape == (len(catalogo), DIMENSION)
    assert torch.allclose(e.norm(dim=1), torch.ones(len(catalogo)), atol=1e-5)
    assert 40_000 < contar_parametros(modelo) < 100_000


def test_torre_en_python_puro_da_lo_mismo_que_pytorch(modelo, catalogo, vocab, tmp_path):
    ruta = tmp_path / "modelo_prueba.json"
    exportar_torre_usuario(modelo, vocab, "prueba", ruta)
    torre = _torre_python()
    exportado = torre.cargar_modelo(ruta)
    rng = np.random.default_rng(0)
    nombres = [d.nombre_cientifico for d in catalogo.dinosaurios]
    indice = {n: i for i, n in enumerate(nombres)}
    with torch.no_grad():
        embeddings = modelo.embeddings_dinosaurios()
    casos = [({}, [])]  # sin cuestionario ni historia
    for _ in range(15):
        cuestionario = {
            p: list(rng.choice(vocab.opciones(p), size=int(rng.integers(0, 3)), replace=False))
            for p in ("grupo", "dieta", "periodo", "region")
        }
        tipos = ["vista", "busqueda", "me_gusta", "favorito", "no_me_interesa"]
        historia = [
            (nombres[int(rng.integers(len(nombres)))], tipos[int(rng.integers(5))]) for _ in range(20)
        ]
        casos.append((cuestionario, historia))
    for cuestionario, historia in casos:
        positivos, negativos = pesos_historia(historia, indice)
        pos, neg = _tensores_historia([(positivos, negativos)], len(nombres))
        with torch.no_grad():
            esperado = modelo.torre_usuario(
                torch.from_numpy(vector_cuestionario(cuestionario, vocab))[None], pos, neg, embeddings
            )[0]
        obtenido = torre.vector_usuario(
            exportado,
            cuestionario,
            [(embeddings[i].tolist(), p) for i, p in positivos.items()],
            [embeddings[i].tolist() for i in negativos],
        )
        assert len(obtenido) == DIMENSION
        assert np.abs(np.array(obtenido) - esperado.numpy()).max() < 1e-5


def test_modelo_exportado_en_el_backend_es_valido(vocab):
    ruta = RAIZ / "backend" / "app" / "recomendador" / "modelo_v1.json"
    if not ruta.exists():
        pytest.skip("Todavía no se entrena (python train.py)")
    torre = _torre_python()
    exportado = torre.cargar_modelo(ruta)
    assert exportado["dimension"] == DIMENSION
    assert exportado["vocabulario"] == vocab.a_dict()
    v = torre.vector_usuario(exportado, {"grupo": ["teropodo"]}, [], [])
    assert abs(sum(x * x for x in v) - 1) < 1e-6
    assert ruta.stat().st_size < 1_000_000


def test_recomendar_excluye_y_limita_por_grupo():
    puntuaciones = np.array([9, 8, 7, 6, 5, 4, 3, 2, 1, 0, -1, -2], dtype=float)
    grupos = ["a"] * 8 + ["b", "b", "c", "c"]
    lista = recomendar(puntuaciones, excluidos={0}, grupos=grupos, k=10)
    assert 0 not in lista
    assert lista[:4] == [1, 2, 3, 4]  # 4 del grupo «a»
    assert lista[4:8] == [8, 9, 10, 11]  # luego los otros grupos
    assert lista[8:] == [5, 6]  # se completa con los que quedaron fuera
    assert len(lista) == len(set(lista)) == 10


def test_metricas():
    relevantes = {3: 2, 7: 1}
    assert recall([3, 1, 2], relevantes) == 0.5
    assert ndcg([3, 7], relevantes) == pytest.approx(1.0)
    assert ndcg([7, 3], relevantes) < 1.0
    assert ndcg([1, 2], relevantes) == 0.0


def test_entrenamiento_no_recibe_el_conjunto_de_prueba():
    assert "prueba" not in Datos.__dataclass_fields__
