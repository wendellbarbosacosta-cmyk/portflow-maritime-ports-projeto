"""Suíte de testes unitários e validação portuária PortFlow Analytics."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline_port_maritime_analytics import (
    DEFAULT_DATASET_PATH,
    PortFlowConfig,
    answer_business_questions,
    calcular_kpis_executivos,
    carregar_ou_gerar_base,
    classificar_espera_fundeio,
    classificar_esperas_fundeio,
    classificar_ocupacao_patio,
    classificar_ocupacoes_patio,
    classificar_produtividade_berco,
    classificar_produtividades_berco,
    gerar_base_portuaria,
    gerar_visualizacoes,
    responder_pergunta_1,
    responder_pergunta_2,
    simular_plano_terminal_inteligente,
)


def test_config_defaults_and_immutability() -> None:
    """Garante imutabilidade e custos unitários do Plano Inteligente."""
    cfg = PortFlowConfig()
    assert cfg.custo_tos_ocr_por_op_rs == 145_000.0
    assert cfg.custo_automacao_sts_rtg_por_op_rs == 185_000.0
    assert cfg.custo_despacho_porto_sem_papel_rs == 72_000.0
    with pytest.raises(AttributeError):
        cfg.tos_ganho_mph = 25.0  # type: ignore[misc]


def test_scalar_and_vectorized_classifiers() -> None:
    """Verifica paridade total entre classificadores escalares e vetorizados."""
    mphs = [52.0, 69.9, 70.0, 94.9, 95.0, 118.0]
    ocups = [55.0, 68.0, 80.0, 80.1, 93.0]
    esperas = [4.0, 8.0, 20.0, 20.1, 42.0]

    assert [classificar_produtividade_berco(v) for v in mphs] == list(
        classificar_produtividades_berco(np.array(mphs))
    )
    assert [classificar_ocupacao_patio(v) for v in ocups] == list(
        classificar_ocupacoes_patio(np.array(ocups))
    )
    assert [classificar_espera_fundeio(v) for v in esperas] == list(
        classificar_esperas_fundeio(np.array(esperas))
    )


def test_gerar_base_portuaria_vectorized_integrity() -> None:
    """Valida geração vetorizada determinística, schema e zero nulos."""
    df_a = gerar_base_portuaria(n_registros=120, seed=42)
    df_b = gerar_base_portuaria(n_registros=120, seed=42)

    assert df_a.shape == (120, 19)
    assert df_a.isna().sum().sum() == 0
    pd.testing.assert_frame_equal(df_a, df_b)
    assert set(df_a["possui_tos_ocr_digital"].unique()).issubset({0, 1})


def test_calibrated_csv_identities_and_totals() -> None:
    """Valida consistência contábil e matemática na base portuária real."""
    assert DEFAULT_DATASET_PATH.exists()
    df = carregar_ou_gerar_base(DEFAULT_DATASET_PATH)

    assert df.shape == (500, 19)
    assert df.isna().sum().sum() == 0

    dreno_diff = (
        df["dreno_operacional_total_rs"]
        - (df["custo_demurrage_anual_rs"] + df["custo_rehandling_anual_rs"])
    ).abs().max()
    rehandling_diff = (
        df["custo_rehandling_anual_rs"]
        - (
            df["volume_teus_anual"]
            * (df["taxa_rehandling_pct"] / 100.0)
            * 118.0
        ).round()
    ).abs().max()

    assert dreno_diff == 0
    assert rehandling_diff <= 1.0


def test_calcular_kpis_executivos_weighted_metrics() -> None:
    """Valida KPIs ponderados por TEUs e prova causal TOS + Gate OCR."""
    df = carregar_ou_gerar_base(DEFAULT_DATASET_PATH)
    kpis = calcular_kpis_executivos(df)

    assert kpis["total_operacoes"] == 500.0
    assert kpis["volume_teus_total"] == 5_421_709.0
    assert round(kpis["receita_tarifaria_total_rs"] / 1e9, 2) == 8.28
    assert round(kpis["produtividade_media_mph"], 1) == 79.4
    assert round(kpis["espera_fundeio_media_h"], 1) == 25.0
    assert round(kpis["ocupacao_patio_media_pct"], 1) == 79.3
    assert round(kpis["rehandling_medio_pct"], 1) == 24.9
    assert round(kpis["cobertura_tos_ocr_pct"], 1) == 35.8
    assert round(kpis["dreno_operacional_total_rs"] / 1e6, 2) == 421.64
    assert round(kpis["mph_com_tos"], 1) == 99.9
    assert round(kpis["mph_sem_tos"], 1) == 68.0


def test_simular_plano_terminal_inteligente_vectorized() -> None:
    """Valida ganhos operacionais, economia, payback e ROI do plano."""
    df = carregar_ou_gerar_base(DEFAULT_DATASET_PATH)
    sim = simular_plano_terminal_inteligente(df)

    assert int(sim["operacoes_impactadas"]) == 421
    assert round(sim["economia_tos_ocr_rs"] / 1e6, 2) == 108.17
    assert round(sim["economia_automacao_rs"] / 1e6, 2) == 80.16
    assert round(sim["economia_despacho_rs"] / 1e6, 2) == 54.90
    assert round(sim["economia_total_rs"] / 1e6, 2) == 243.23
    assert round(sim["investimento_ano1_rs"] / 1e6, 2) == 145.63
    assert round(sim["ganho_liquido_ano1_rs"] / 1e6, 2) == 97.60
    assert round(sim["payback_meses"], 1) == 7.2
    assert round(sim["roi_ano1_multiplo"], 2) == 1.67
    assert round(sim["mph_projetado"], 1) == 96.0
    assert round(sim["espera_projetada_h"], 1) == 13.1
    assert round(sim["ocupacao_projetada_pct"], 1) == 66.8


def test_question_1_complexos_weighted_espera() -> None:
    """Confirma liderança de Santos no dreno e benchmark de Itapoá."""
    df = carregar_ou_gerar_base(DEFAULT_DATASET_PATH)
    q1 = responder_pergunta_1(df)

    santos = q1.loc[
        q1["complexo_portuario"] == "Porto de Santos (SP)"
    ].iloc[0]
    itapoa = q1.loc[
        q1["complexo_portuario"] == "Itapoá & Navegantes (SC)"
    ].iloc[0]

    assert santos["dreno_mi"] == 151.30
    assert santos["espera_media_h"] == 31.4
    assert itapoa["mph_medio"] == 89.5
    assert itapoa["espera_media_h"] == 16.6


def test_question_2_patio_saturation_non_linear() -> None:
    """Confirma salto de re-handling e espera acima de 80% de ocupação."""
    df = carregar_ou_gerar_base(DEFAULT_DATASET_PATH)
    q2 = responder_pergunta_2(df)

    sat = q2.loc[
        q2["tier_ocupacao_patio"] == "Pátio Saturado (> 80%)"
    ].iloc[0]
    flu = q2.loc[q2["tier_ocupacao_patio"] == "Pátio Fluido (< 68%)"].iloc[0]

    assert int(sat["operacoes"]) == 231
    assert sat["rehandling_medio_pct"] == 34.5
    assert sat["espera_media_h"] == 35.4
    assert int(flu["operacoes"]) == 63
    assert flu["rehandling_medio_pct"] == 8.8
    assert flu["espera_media_h"] == 8.6


def test_answer_business_questions_structure() -> None:
    """Valida retorno consolidado das 3 perguntas executivas."""
    df = gerar_base_portuaria(n_registros=80, seed=7)
    answers = answer_business_questions(df)

    assert set(answers.keys()) == {
        "pergunta_1_complexos",
        "pergunta_2_saturacao_patio",
        "pergunta_3_plano_inteligente",
    }
    assert isinstance(answers["pergunta_1_complexos"], pd.DataFrame)
    assert isinstance(answers["pergunta_2_saturacao_patio"], pd.DataFrame)
    assert isinstance(answers["pergunta_3_plano_inteligente"], dict)


def test_gerar_visualizacoes_creates_artifacts(tmp_path: Path) -> None:
    """Verifica criação dos 2 gráficos PNG (300 DPI) e do HTML Plotly."""
    df = carregar_ou_gerar_base(DEFAULT_DATASET_PATH)
    artifacts = gerar_visualizacoes(df, output_dir=tmp_path)

    for key in (
        "dreno_complexo_chart",
        "tos_produtividade_chart",
        "matriz_congestionamento_html",
    ):
        artifact_path = artifacts[key]
        assert artifact_path.exists()
        assert artifact_path.stat().st_size > 10_000
