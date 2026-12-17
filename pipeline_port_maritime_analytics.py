#!/usr/bin/env python3
"""PortFlow Analytics — Pipeline Executivo de Operações Portuárias (ANTAQ).

Segmento: Portos, Navegação Marítima & Terminais de Contêineres (ANTAQ)
Objetivo: Diagnosticar gargalos de Produtividade de Berço (MPH), fila em
fundeio (Demurrage), saturação de pátio (> 80%) e impacto causal de
TOS + Gate OCR Digital em 12 meses.

Autor: Wendell Barbosa Costa
Padrão de Código: PEP 8, Type Hints, NumPy/Pandas vetorizado, Seaborn 300 DPI
e Plotly Dark interativo.
"""

from __future__ import annotations

import io
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import seaborn as sns

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
elif isinstance(getattr(sys.stdout, "buffer", None), io.BufferedWriter):
    sys.stdout = io.TextIOWrapper(
        sys.stdout.buffer, encoding="utf-8", errors="replace"
    )

# =============================================================================
# CONSTANTES & REGRAS DE NEGÓCIO (PADRÃO ANTAQ / TERMINAIS DE CONTÊINERES)
# =============================================================================

OUTPUT_DIR: Path = Path("relatorios_portos_maritimo")
DEFAULT_DATASET_PATH: Path = Path("dataset_portos_maritimo_operacoes.csv")
RANDOM_SEED: int = 42
TOTAL_OPERACOES: int = 500

MPH_GARGALO_CRITICO: float = 70.0
MPH_CLASSE_MUNDIAL: float = 95.0
OCUPACAO_PATIO_ALERTA: float = 68.0
OCUPACAO_PATIO_SATURADO: float = 80.0
ESPERA_FLUIDA_HORAS: float = 8.0
ESPERA_CRITICA_HORAS: float = 20.0
CUSTO_REHANDLING_POR_MOV_RS: float = 118.0

# Investimentos unitários médios do plano de modernização (Ano 1)
CUSTO_TOS_OCR_POR_OP_RS: float = 145_000.0
CUSTO_AUTOMACAO_STS_RTG_POR_OP_RS: float = 185_000.0
CUSTO_DESPACHO_PORTO_SEM_PAPEL_RS: float = 72_000.0


@dataclass(frozen=True)
class OperationProfile:
    """Parâmetros estruturais de cada perfil de operação portuária."""

    nome: str
    peso: float
    teus_min: int
    teus_max: int
    tarifa_teu_rs: float
    base_mph: float
    base_ocupacao: float
    base_espera_h: float
    base_dwell_d: float
    prob_tos_ocr: float
    demurrage_hora_rs: float


@dataclass(frozen=True)
class PortFlowConfig:
    """Parâmetros imutáveis do Plano Terminal Inteligente Completo."""

    custo_tos_ocr_por_op_rs: float = CUSTO_TOS_OCR_POR_OP_RS
    custo_automacao_sts_rtg_por_op_rs: float = (
        CUSTO_AUTOMACAO_STS_RTG_POR_OP_RS
    )
    custo_despacho_porto_sem_papel_rs: float = (
        CUSTO_DESPACHO_PORTO_SEM_PAPEL_RS
    )
    tos_trigger_espera_h: float = 10.0
    tos_trigger_mph: float = 85.0
    tos_espera_critica_h: float = 20.0
    tos_fator_demurrage_critica: float = 0.38
    tos_fator_demurrage_base: float = 0.30
    tos_fator_rehandling: float = 0.16
    tos_ganho_mph: float = 13.5
    tos_corte_ocupacao_pct: float = 3.8
    auto_trigger_mph: float = 82.0
    auto_trigger_rehandling_pct: float = 18.0
    auto_patio_saturado_pct: float = 80.0
    auto_fator_rehandling_saturado: float = 0.42
    auto_fator_rehandling_base: float = 0.34
    auto_fator_demurrage: float = 0.22
    auto_ganho_mph: float = 11.2
    auto_mult_espera: float = 0.84
    auto_corte_ocupacao_pct: float = 4.2
    despacho_trigger_ocupacao_pct: float = 72.0
    despacho_trigger_dwell_dias: float = 6.5
    despacho_fator_demurrage: float = 0.24
    despacho_fator_rehandling: float = 0.28
    despacho_corte_ocupacao_pct: float = 8.5
    despacho_mult_espera: float = 0.85


OPERATION_PROFILES: Tuple[OperationProfile, ...] = (
    OperationProfile(
        nome="Contêineres Longo Curso (Imp/Exp)",
        peso=0.40,
        teus_min=9_500,
        teus_max=24_500,
        tarifa_teu_rs=1_480.0,
        base_mph=81.5,
        base_ocupacao=81.2,
        base_espera_h=22.8,
        base_dwell_d=7.4,
        prob_tos_ocr=0.34,
        demurrage_hora_rs=14_200.0,
    ),
    OperationProfile(
        nome="Cabotagem & Feeder Costeiro",
        peso=0.24,
        teus_min=5_200,
        teus_max=13_800,
        tarifa_teu_rs=1_120.0,
        base_mph=76.0,
        base_ocupacao=73.5,
        base_espera_h=15.6,
        base_dwell_d=5.8,
        prob_tos_ocr=0.38,
        demurrage_hora_rs=9_600.0,
    ),
    OperationProfile(
        nome="Carga Refrigerada (Reefer)",
        peso=0.20,
        teus_min=3_600,
        teus_max=9_800,
        tarifa_teu_rs=2_260.0,
        base_mph=87.5,
        base_ocupacao=76.8,
        base_espera_h=13.4,
        base_dwell_d=6.1,
        prob_tos_ocr=0.46,
        demurrage_hora_rs=16_800.0,
    ),
    OperationProfile(
        nome="Carga Geral & Projeto (Breakbulk)",
        peso=0.16,
        teus_min=2_400,
        teus_max=6_800,
        tarifa_teu_rs=1_650.0,
        base_mph=58.5,
        base_ocupacao=77.4,
        base_espera_h=19.2,
        base_dwell_d=8.6,
        prob_tos_ocr=0.22,
        demurrage_hora_rs=11_800.0,
    ),
)

PORT_COMPLEXES: Tuple[Tuple[str, float, float, float, float], ...] = (
    ("Porto de Santos (SP)", 0.30, -3.2, 5.4, 5.8),
    ("Paranaguá & Antonina (PR)", 0.22, -2.1, 3.6, 3.2),
    ("Itapoá & Navegantes (SC)", 0.18, 7.4, -4.8, -5.4),
    ("Suape & Pecém (PE/CE)", 0.16, 2.8, -2.4, -3.2),
    ("Rio de Janeiro & Vitória (RJ/ES)", 0.14, -4.4, 4.1, 3.9),
)


# =============================================================================
# FUNÇÕES DE REGRAS DE NEGÓCIO (ESCALAR + VETORIZADA)
# =============================================================================


def classificar_produtividade_berco(mph: float) -> str:
    """Classifica produtividade de berço em movimentos por hora (MPH)."""
    if mph < MPH_GARGALO_CRITICO:
        return "Gargalo Crítico (< 70 MPH)"
    if mph < MPH_CLASSE_MUNDIAL:
        return "Operação Regular (70 - 94 MPH)"
    return "Classe Mundial (>= 95 MPH)"


def classificar_produtividades_berco(
    mph_values: pd.Series | np.ndarray,
) -> np.ndarray:
    """Classificação vetorizada da produtividade de berço (MPH)."""
    vals = np.asarray(mph_values, dtype=float)
    return np.select(
        [vals < MPH_GARGALO_CRITICO, vals < MPH_CLASSE_MUNDIAL],
        ["Gargalo Crítico (< 70 MPH)", "Operação Regular (70 - 94 MPH)"],
        default="Classe Mundial (>= 95 MPH)",
    )


def classificar_ocupacao_patio(ocupacao_pct: float) -> str:
    """Classifica saturação de pátio de contêineres (limiar crítico 80%)."""
    if ocupacao_pct > OCUPACAO_PATIO_SATURADO:
        return "Pátio Saturado (> 80%)"
    if ocupacao_pct >= OCUPACAO_PATIO_ALERTA:
        return "Alerta de Congestionamento (68% - 80%)"
    return "Pátio Fluido (< 68%)"


def classificar_ocupacoes_patio(
    ocupacoes_pct: pd.Series | np.ndarray,
) -> np.ndarray:
    """Classificação vetorizada da saturação de pátio."""
    vals = np.asarray(ocupacoes_pct, dtype=float)
    return np.select(
        [vals > OCUPACAO_PATIO_SATURADO, vals >= OCUPACAO_PATIO_ALERTA],
        [
            "Pátio Saturado (> 80%)",
            "Alerta de Congestionamento (68% - 80%)",
        ],
        default="Pátio Fluido (< 68%)",
    )


def classificar_espera_fundeio(espera_horas: float) -> str:
    """Classifica tempo médio de fila em fundeio antes da atracação."""
    if espera_horas > ESPERA_CRITICA_HORAS:
        return "Fila Crítica / Demurrage (> 20h)"
    if espera_horas >= ESPERA_FLUIDA_HORAS:
        return "Espera Moderada (8h - 20h)"
    return "Atracação Fluida (< 8h)"


def classificar_esperas_fundeio(
    esperas_h: pd.Series | np.ndarray,
) -> np.ndarray:
    """Classificação vetorizada do tempo de espera em fundeio."""
    vals = np.asarray(esperas_h, dtype=float)
    return np.select(
        [vals > ESPERA_CRITICA_HORAS, vals >= ESPERA_FLUIDA_HORAS],
        ["Fila Crítica / Demurrage (> 20h)", "Espera Moderada (8h - 20h)"],
        default="Atracação Fluida (< 8h)",
    )


# =============================================================================
# 1. INGESTÃO E GERAÇÃO VETORIZADA DA BASE PORTUÁRIA
# =============================================================================


def gerar_base_portuaria(
    n_registros: int = TOTAL_OPERACOES,
    seed: int = RANDOM_SEED,
) -> pd.DataFrame:
    """Gera base determinística vetorizada de operações (PRT-9501..)."""
    rng = np.random.default_rng(seed)

    op_nomes = np.array([p.nome for p in OPERATION_PROFILES])
    op_pesos = np.array([p.peso for p in OPERATION_PROFILES])
    op_teus_min = np.array([p.teus_min for p in OPERATION_PROFILES])
    op_teus_max = np.array([p.teus_max for p in OPERATION_PROFILES])
    op_tarifa = np.array([p.tarifa_teu_rs for p in OPERATION_PROFILES])
    op_mph = np.array([p.base_mph for p in OPERATION_PROFILES])
    op_ocup = np.array([p.base_ocupacao for p in OPERATION_PROFILES])
    op_espera = np.array([p.base_espera_h for p in OPERATION_PROFILES])
    op_dwell = np.array([p.base_dwell_d for p in OPERATION_PROFILES])
    op_prob_tos = np.array([p.prob_tos_ocr for p in OPERATION_PROFILES])
    op_demurrage = np.array([p.demurrage_hora_rs for p in OPERATION_PROFILES])

    cx_nomes = np.array([c[0] for c in PORT_COMPLEXES])
    cx_pesos = np.array([c[1] for c in PORT_COMPLEXES])
    cx_mph_delta = np.array([c[2] for c in PORT_COMPLEXES])
    cx_espera_delta = np.array([c[3] for c in PORT_COMPLEXES])
    cx_ocup_delta = np.array([c[4] for c in PORT_COMPLEXES])

    op_idx = rng.choice(len(OPERATION_PROFILES), size=n_registros, p=op_pesos)
    cx_idx = rng.choice(len(PORT_COMPLEXES), size=n_registros, p=cx_pesos)

    possui_tos = (rng.random(n_registros) < op_prob_tos[op_idx]).astype(int)
    tos_bool = possui_tos.astype(bool)

    teus_ano = rng.integers(op_teus_min[op_idx], op_teus_max[op_idx] + 1)
    navios_ano = np.maximum(
        14,
        np.rint(teus_ano / rng.uniform(220.0, 360.0, size=n_registros)),
    ).astype(int)
    receita_anual = np.rint(
        teus_ano
        * op_tarifa[op_idx]
        * rng.uniform(0.92, 1.10, size=n_registros)
    ).astype(int)

    ocupacao_pct = np.round(
        np.clip(
            op_ocup[op_idx]
            + cx_ocup_delta[cx_idx]
            + np.where(tos_bool, -9.5, 4.2)
            + rng.uniform(-8.0, 8.0, size=n_registros),
            46.0,
            96.5,
        ),
        1,
    )
    penalidade_sat = np.where(
        ocupacao_pct > 80.0, (ocupacao_pct - 80.0) * 0.95, 0.0
    )

    mph = np.round(
        np.clip(
            op_mph[op_idx]
            + cx_mph_delta[cx_idx]
            + np.where(tos_bool, 19.4, -6.2)
            - penalidade_sat
            + rng.uniform(-9.0, 9.0, size=n_registros),
            42.0,
            124.0,
        ),
        1,
    )
    espera_h = np.round(
        np.clip(
            op_espera[op_idx]
            + cx_espera_delta[cx_idx]
            + np.where(tos_bool, -9.2, 4.8)
            + penalidade_sat * 1.15
            + rng.uniform(-5.5, 5.5, size=n_registros),
            2.2,
            48.0,
        ),
        1,
    )
    dwell_dias = np.round(
        np.clip(
            op_dwell[op_idx]
            + (ocupacao_pct - 74.0) * 0.14
            + np.where(tos_bool, -1.4, 0.7)
            + rng.uniform(-1.2, 1.2, size=n_registros),
            2.4,
            14.8,
        ),
        1,
    )
    rehandling_pct = np.round(
        np.clip(
            12.5
            + np.maximum(0.0, ocupacao_pct - 62.0) * 0.58
            + np.where(ocupacao_pct > 80.0, (ocupacao_pct - 80.0) * 0.85, 0.0)
            + np.where(tos_bool, -4.8, 2.1)
            + rng.uniform(-2.5, 2.5, size=n_registros),
            6.5,
            44.0,
        ),
        1,
    )
    pontualidade_pct = np.round(
        np.clip(
            88.0
            - espera_h * 0.92
            + np.where(tos_bool, 6.5, -2.5)
            + rng.uniform(-4.0, 4.0, size=n_registros),
            45.0,
            98.0,
        ),
        1,
    )

    horas_excedentes = np.maximum(0.0, espera_h - 6.0)
    fator_berco = np.select(
        [mph < 70.0, mph < 85.0],
        [1.24, 1.08],
        default=0.94,
    )
    custo_demurrage = np.rint(
        navios_ano
        * horas_excedentes
        * op_demurrage[op_idx]
        * 0.046
        * fator_berco
    ).astype(int)
    custo_rehandling = np.rint(
        teus_ano * (rehandling_pct / 100.0) * CUSTO_REHANDLING_POR_MOV_RS
    ).astype(int)
    dreno_total = custo_demurrage + custo_rehandling

    id_operacoes = np.array([f"PRT-{9501 + idx}" for idx in range(n_registros)])

    return pd.DataFrame(
        {
            "id_operacao": id_operacoes,
            "complexo_portuario": cx_nomes[cx_idx],
            "tipo_operacao": op_nomes[op_idx],
            "navios_escala_anual": navios_ano,
            "volume_teus_anual": teus_ano,
            "receita_tarifaria_anual_rs": receita_anual,
            "produtividade_berco_mph": mph,
            "tier_produtividade": classificar_produtividades_berco(mph),
            "tempo_espera_fundeio_horas": espera_h,
            "tier_espera_fundeio": classificar_esperas_fundeio(espera_h),
            "ocupacao_patio_pct": ocupacao_pct,
            "tier_ocupacao_patio": classificar_ocupacoes_patio(ocupacao_pct),
            "dwell_time_dias": dwell_dias,
            "taxa_rehandling_pct": rehandling_pct,
            "possui_tos_ocr_digital": possui_tos,
            "custo_demurrage_anual_rs": custo_demurrage,
            "custo_rehandling_anual_rs": custo_rehandling,
            "dreno_operacional_total_rs": dreno_total,
            "indice_pontualidade_berco_pct": pontualidade_pct,
        }
    )


def carregar_ou_gerar_base(
    csv_path: Path = DEFAULT_DATASET_PATH,
) -> pd.DataFrame:
    """Carrega a base calibrada existente ou gera uma nova se ausente."""
    if csv_path.exists():
        df = pd.read_csv(csv_path)
    else:
        df = gerar_base_portuaria()
    df["possui_tos_ocr_digital"] = df["possui_tos_ocr_digital"].astype(int)
    return df


# =============================================================================
# 2. CÁLCULO DE KPIS EXECUTIVOS, PERGUNTAS & SIMULADOR VETORIZADO
# =============================================================================


def calcular_kpis_executivos(df: pd.DataFrame) -> Dict[str, float]:
    """Calcula KPIs ponderados por volume de TEUs e provas causais."""
    pesos = df["volume_teus_anual"].to_numpy(dtype=float)
    total_teus = float(pesos.sum())

    tos_mask = df["possui_tos_ocr_digital"].astype(bool)
    com_tos = df.loc[tos_mask]
    sem_tos = df.loc[~tos_mask]
    patio_saturado = df.loc[
        df["ocupacao_patio_pct"] > OCUPACAO_PATIO_SATURADO
    ]
    patio_fluido = df.loc[df["ocupacao_patio_pct"] < OCUPACAO_PATIO_ALERTA]

    return {
        "total_operacoes": float(len(df)),
        "volume_teus_total": total_teus,
        "receita_tarifaria_total_rs": float(
            df["receita_tarifaria_anual_rs"].sum()
        ),
        "produtividade_media_mph": float(
            np.average(df["produtividade_berco_mph"], weights=pesos)
        ),
        "espera_fundeio_media_h": float(
            np.average(df["tempo_espera_fundeio_horas"], weights=pesos)
        ),
        "ocupacao_patio_media_pct": float(
            np.average(df["ocupacao_patio_pct"], weights=pesos)
        ),
        "dwell_time_medio_dias": float(
            np.average(df["dwell_time_dias"], weights=pesos)
        ),
        "rehandling_medio_pct": float(
            np.average(df["taxa_rehandling_pct"], weights=pesos)
        ),
        "pontualidade_berco_pct": float(
            np.average(df["indice_pontualidade_berco_pct"], weights=pesos)
        ),
        "cobertura_tos_ocr_pct": float(
            (com_tos["volume_teus_anual"].sum() / total_teus) * 100.0
        ),
        "custo_demurrage_total_rs": float(df["custo_demurrage_anual_rs"].sum()),
        "custo_rehandling_total_rs": float(
            df["custo_rehandling_anual_rs"].sum()
        ),
        "dreno_operacional_total_rs": float(
            df["dreno_operacional_total_rs"].sum()
        ),
        "mph_com_tos": float(
            np.average(
                com_tos["produtividade_berco_mph"],
                weights=com_tos["volume_teus_anual"],
            )
        ),
        "mph_sem_tos": float(
            np.average(
                sem_tos["produtividade_berco_mph"],
                weights=sem_tos["volume_teus_anual"],
            )
        ),
        "espera_com_tos_h": float(
            np.average(
                com_tos["tempo_espera_fundeio_horas"],
                weights=com_tos["volume_teus_anual"],
            )
        ),
        "espera_sem_tos_h": float(
            np.average(
                sem_tos["tempo_espera_fundeio_horas"],
                weights=sem_tos["volume_teus_anual"],
            )
        ),
        "rehandling_patio_saturado_pct": float(
            np.average(
                patio_saturado["taxa_rehandling_pct"],
                weights=patio_saturado["volume_teus_anual"],
            )
        ),
        "rehandling_patio_fluido_pct": float(
            np.average(
                patio_fluido["taxa_rehandling_pct"],
                weights=patio_fluido["volume_teus_anual"],
            )
        ),
    }


def simular_plano_terminal_inteligente(
    df: pd.DataFrame,
    config: Optional[PortFlowConfig] = None,
) -> Dict[str, float]:
    """Simula de forma vetorizada as 3 alavancas de modernização em 12 meses."""
    cfg = config or PortFlowConfig()

    mph_orig = df["produtividade_berco_mph"].to_numpy(dtype=float)
    espera_orig = df["tempo_espera_fundeio_horas"].to_numpy(dtype=float)
    ocup_orig = df["ocupacao_patio_pct"].to_numpy(dtype=float)
    dwell_orig = df["dwell_time_dias"].to_numpy(dtype=float)
    reh_orig = df["taxa_rehandling_pct"].to_numpy(dtype=float)
    dem_rest = df["custo_demurrage_anual_rs"].to_numpy(dtype=float)
    reh_rest = df["custo_rehandling_anual_rs"].to_numpy(dtype=float)
    tos_bool = df["possui_tos_ocr_digital"].astype(bool).to_numpy()
    pesos = df["volume_teus_anual"].to_numpy(dtype=float)

    mph_proj = mph_orig.copy()
    espera_proj = espera_orig.copy()
    ocup_proj = ocup_orig.copy()

    # Alavanca 1: TOS Preditivo + Gate OCR & Agendamento Digital
    elig_tos = (~tos_bool) & (
        (espera_proj >= cfg.tos_trigger_espera_h)
        | (mph_proj < cfg.tos_trigger_mph)
    )
    fator_tos = np.where(
        espera_proj > cfg.tos_espera_critica_h,
        cfg.tos_fator_demurrage_critica,
        cfg.tos_fator_demurrage_base,
    )
    e1_dem = np.where(elig_tos, dem_rest * fator_tos, 0.0)
    e1_reh = np.where(elig_tos, reh_rest * cfg.tos_fator_rehandling, 0.0)
    dem_rest = dem_rest - e1_dem
    reh_rest = reh_rest - e1_reh
    mph_proj = np.where(
        elig_tos, np.minimum(125.0, mph_proj + cfg.tos_ganho_mph), mph_proj
    )
    espera_proj = np.where(
        elig_tos, np.maximum(2.5, espera_proj * (1.0 - fator_tos)), espera_proj
    )
    ocup_proj = np.where(
        elig_tos,
        np.maximum(52.0, ocup_proj - cfg.tos_corte_ocupacao_pct),
        ocup_proj,
    )

    # Alavanca 2: Automação de Guindastes STS/RTG + Otimização de Pilhas
    elig_auto = (mph_orig < cfg.auto_trigger_mph) | (
        reh_orig >= cfg.auto_trigger_rehandling_pct
    )
    fator_auto_reh = np.where(
        ocup_orig > cfg.auto_patio_saturado_pct,
        cfg.auto_fator_rehandling_saturado,
        cfg.auto_fator_rehandling_base,
    )
    e2_reh = np.where(elig_auto, reh_rest * fator_auto_reh, 0.0)
    e2_dem = np.where(elig_auto, dem_rest * cfg.auto_fator_demurrage, 0.0)
    reh_rest = reh_rest - e2_reh
    dem_rest = dem_rest - e2_dem
    mph_proj = np.where(
        elig_auto, np.minimum(128.0, mph_proj + cfg.auto_ganho_mph), mph_proj
    )
    espera_proj = np.where(
        elig_auto,
        np.maximum(2.2, espera_proj * cfg.auto_mult_espera),
        espera_proj,
    )
    ocup_proj = np.where(
        elig_auto,
        np.maximum(50.0, ocup_proj - cfg.auto_corte_ocupacao_pct),
        ocup_proj,
    )

    # Alavanca 3: Despacho Antecipado Canal Verde / Porto Sem Papel
    elig_desp = (ocup_orig >= cfg.despacho_trigger_ocupacao_pct) | (
        dwell_orig >= cfg.despacho_trigger_dwell_dias
    )
    e3_dem = np.where(elig_desp, dem_rest * cfg.despacho_fator_demurrage, 0.0)
    e3_reh = np.where(
        elig_desp, reh_rest * cfg.despacho_fator_rehandling, 0.0
    )
    ocup_proj = np.where(
        elig_desp,
        np.maximum(48.0, ocup_proj - cfg.despacho_corte_ocupacao_pct),
        ocup_proj,
    )
    espera_proj = np.where(
        elig_desp,
        np.maximum(2.0, espera_proj * cfg.despacho_mult_espera),
        espera_proj,
    )

    eco_tos = float((e1_dem + e1_reh).sum())
    eco_auto = float((e2_reh + e2_dem).sum())
    eco_despacho = float((e3_dem + e3_reh).sum())
    economia_total = eco_tos + eco_auto + eco_despacho

    investimento = float(
        elig_tos.sum() * cfg.custo_tos_ocr_por_op_rs
        + elig_auto.sum() * cfg.custo_automacao_sts_rtg_por_op_rs
        + elig_desp.sum() * cfg.custo_despacho_porto_sem_papel_rs
    )
    ganho_liquido = economia_total - investimento
    operacoes_impactadas = int((elig_tos | elig_auto | elig_desp).sum())

    return {
        "mph_projetado": float(np.average(mph_proj, weights=pesos)),
        "espera_projetada_h": float(np.average(espera_proj, weights=pesos)),
        "ocupacao_projetada_pct": float(np.average(ocup_proj, weights=pesos)),
        "economia_tos_ocr_rs": eco_tos,
        "economia_automacao_rs": eco_auto,
        "economia_despacho_rs": eco_despacho,
        "economia_total_rs": economia_total,
        "investimento_ano1_rs": investimento,
        "ganho_liquido_ano1_rs": ganho_liquido,
        "payback_meses": (
            (investimento / economia_total) * 12.0
            if economia_total > 0
            else 0.0
        ),
        "roi_ano1_multiplo": (
            economia_total / investimento if investimento > 0 else 0.0
        ),
        "operacoes_impactadas": float(operacoes_impactadas),
    }


def _weighted_port_summary(
    df: pd.DataFrame, group_col: str
) -> pd.DataFrame:
    """Agrupa métricas operacionais portuárias ponderadas por TEUs anuais."""
    work = df.copy()
    w = work["volume_teus_anual"].astype(float)
    work["w_mph"] = work["produtividade_berco_mph"] * w
    work["w_espera"] = work["tempo_espera_fundeio_horas"] * w
    work["w_ocup"] = work["ocupacao_patio_pct"] * w
    work["w_reh"] = work["taxa_rehandling_pct"] * w

    summary = work.groupby(group_col, as_index=False).agg(
        operacoes=("id_operacao", "count"),
        teus=("volume_teus_anual", "sum"),
        dreno_rs=("dreno_operacional_total_rs", "sum"),
        w_mph=("w_mph", "sum"),
        w_espera=("w_espera", "sum"),
        w_ocup=("w_ocup", "sum"),
        w_reh=("w_reh", "sum"),
    )
    summary["dreno_mi"] = (summary["dreno_rs"] / 1_000_000.0).round(2)
    summary["mph_medio"] = (summary["w_mph"] / summary["teus"]).round(1)
    summary["espera_media_h"] = (summary["w_espera"] / summary["teus"]).round(
        1
    )
    summary["ocupacao_media_pct"] = (
        summary["w_ocup"] / summary["teus"]
    ).round(1)
    summary["rehandling_medio_pct"] = (
        summary["w_reh"] / summary["teus"]
    ).round(1)

    return summary[
        [
            group_col,
            "operacoes",
            "teus",
            "dreno_mi",
            "mph_medio",
            "espera_media_h",
            "ocupacao_media_pct",
            "rehandling_medio_pct",
        ]
    ]


def responder_pergunta_1(df: pd.DataFrame) -> pd.DataFrame:
    """Pergunta 1: Quais complexos concentram gargalos e dreno anual?"""
    return (
        _weighted_port_summary(df, "complexo_portuario")
        .sort_values("dreno_mi", ascending=False)
        .reset_index(drop=True)
    )


def responder_pergunta_2(df: pd.DataFrame) -> pd.DataFrame:
    """Pergunta 2: Efeito não-linear de re-handling quando pátio > 80%."""
    return (
        _weighted_port_summary(df, "tier_ocupacao_patio")
        .sort_values("rehandling_medio_pct", ascending=False)
        .reset_index(drop=True)
    )


def responder_pergunta_3(
    df: pd.DataFrame,
    config: Optional[PortFlowConfig] = None,
) -> Dict[str, float]:
    """Pergunta 3: ROI, payback e ganho de MPH do Terminal Inteligente."""
    return simular_plano_terminal_inteligente(df, config=config)


def answer_business_questions(
    df: pd.DataFrame,
    config: Optional[PortFlowConfig] = None,
) -> Dict[str, Any]:
    """Consolida as respostas executivas para a Diretoria de Operações."""
    return {
        "pergunta_1_complexos": responder_pergunta_1(df),
        "pergunta_2_saturacao_patio": responder_pergunta_2(df),
        "pergunta_3_plano_inteligente": responder_pergunta_3(df, config=config),
    }


# =============================================================================
# 3. GERAÇÃO DE VISUALIZAÇÕES EXECUTIVAS (SEABORN 300 DPI + PLOTLY HTML)
# =============================================================================


def gerar_visualizacoes(
    df: pd.DataFrame,
    output_dir: Path = OUTPUT_DIR,
) -> Dict[str, Path]:
    """Exporta 2 gráficos Seaborn (300 DPI) e 1 matriz Plotly Dark HTML."""
    output_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")

    # Gráfico 1: Dreno & Espera Média Ponderada por Complexo Portuário
    resumo_cx = responder_pergunta_1(df)

    fig1, ax1 = plt.subplots(figsize=(11.5, 5.5))
    sns.barplot(
        data=resumo_cx,
        x="dreno_mi",
        y="complexo_portuario",
        hue="complexo_portuario",
        palette="YlOrBr_r",
        legend=False,
        ax=ax1,
    )
    ax1.set_xlim(0, float(resumo_cx["dreno_mi"].max()) * 1.42)
    for idx, row in resumo_cx.iterrows():
        ax1.text(
            float(row["dreno_mi"]) + 2.5,
            idx,
            f"R$ {row['dreno_mi']:.1f}M  ({row['espera_media_h']:.1f}h espera)",
            va="center",
            fontsize=9.5,
            fontweight="bold",
            color="#1e293b",
        )
    ax1.set_title(
        "PortFlow — Dreno Operacional Anual & Espera Ponderada por Complexo",
        fontsize=12.5,
        fontweight="bold",
        pad=14,
    )
    ax1.set_xlabel("Dreno Operacional Evitável (R$ Milhões/ano)", fontsize=11)
    ax1.set_ylabel("")
    plt.tight_layout()
    chart_1 = output_dir / "01_dreno_e_espera_por_complexo_portuario.png"
    fig1.savefig(chart_1, dpi=300)
    plt.close(fig1)

    # Gráfico 2: Prova Causal TOS + Gate OCR Digital vs. Produtividade (MPH)
    df_plot = df.copy()
    df_plot["status_tos"] = np.where(
        df_plot["possui_tos_ocr_digital"].astype(bool),
        "Com TOS + Gate OCR Digital",
        "Sem TOS (Operação Manual/Legada)",
    )
    tos_order = [
        "Sem TOS (Operação Manual/Legada)",
        "Com TOS + Gate OCR Digital",
    ]
    tos_palette = {
        "Sem TOS (Operação Manual/Legada)": "#0F172A",
        "Com TOS + Gate OCR Digital": "#EAB308",
    }

    fig2, ax2 = plt.subplots(figsize=(10.5, 5.5))
    sns.boxplot(
        data=df_plot,
        x="status_tos",
        y="produtividade_berco_mph",
        hue="status_tos",
        order=tos_order,
        hue_order=tos_order,
        palette=tos_palette,
        legend=False,
        width=0.45,
        ax=ax2,
    )
    ax2.axhline(
        MPH_CLASSE_MUNDIAL,
        color="#16A34A",
        linestyle="--",
        linewidth=1.6,
        label="Meta Classe Mundial (95 MPH)",
    )
    ax2.axhline(
        MPH_GARGALO_CRITICO,
        color="#DC2626",
        linestyle=":",
        linewidth=1.6,
        label="Limiar de Gargalo Crítico (70 MPH)",
    )
    ax2.set_title(
        "Impacto Causal do TOS Preditivo + Gate OCR na Produtividade (MPH)",
        fontsize=12.5,
        fontweight="bold",
        pad=14,
    )
    ax2.set_xlabel("")
    ax2.set_ylabel("Produtividade de Berço (Movimentos/Hora — MPH)", fontsize=11)
    ax2.legend(loc="lower right")
    plt.tight_layout()
    chart_2 = output_dir / "02_impacto_tos_ocr_produtividade_mph.png"
    fig2.savefig(chart_2, dpi=300)
    plt.close(fig2)

    # Gráfico 3: Matriz Interativa Plotly Dark — Pátio vs. Espera em Fundeio
    fig_plotly = px.scatter(
        df_plot,
        x="ocupacao_patio_pct",
        y="tempo_espera_fundeio_horas",
        size="volume_teus_anual",
        color="tipo_operacao",
        hover_name="id_operacao",
        hover_data=[
            "complexo_portuario",
            "produtividade_berco_mph",
            "taxa_rehandling_pct",
            "status_tos",
            "dreno_operacional_total_rs",
        ],
        title=(
            "PortFlow — Matriz de Congestionamento: Ocupação de Pátio (%) "
            "vs. Espera em Fundeio (h)"
        ),
        labels={
            "ocupacao_patio_pct": "Ocupação de Pátio (%)",
            "tempo_espera_fundeio_horas": "Espera em Fundeio (Horas)",
            "tipo_operacao": "Tipo de Operação",
        },
        template="plotly_dark",
    )
    fig_plotly.add_vline(
        x=OCUPACAO_PATIO_SATURADO,
        line_dash="dash",
        line_color="#FACC15",
        annotation_text="Ponto de Saturação (80%)",
    )
    fig_plotly.add_hline(
        y=ESPERA_CRITICA_HORAS,
        line_dash="dot",
        line_color="#F87171",
        annotation_text="Fila Crítica / Demurrage (20h)",
    )
    html_path = (
        output_dir / "03_matriz_congestionamento_patio_interativa.html"
    )
    fig_plotly.write_html(str(html_path), include_plotlyjs="cdn")

    return {
        "dreno_complexo_chart": chart_1,
        "tos_produtividade_chart": chart_2,
        "matriz_congestionamento_html": html_path,
    }


# =============================================================================
# 4. EXECUÇÃO PRINCIPAL (ORQUESTRAÇÃO)
# =============================================================================


def main() -> None:
    """Orquestra diagnóstico ANTAQ, simulação e exportação sem sobrescrever CSV."""
    print("=" * 78)
    print(
        "PORTFLOW ANALYTICS: PRODUTIVIDADE PORTUÁRIA, DEMURRAGE & PÁTIO (ANTAQ)"
    )
    print("=" * 78)

    df = carregar_ou_gerar_base()
    kpis = calcular_kpis_executivos(df)
    sim = simular_plano_terminal_inteligente(df)

    print(
        f"\n[RESUMO] {int(kpis['total_operacoes'])} operações | "
        f"{int(kpis['volume_teus_total']):,} TEUs/ano | "
        f"Receita Tarifária: R$ {kpis['receita_tarifaria_total_rs'] / 1e9:.2f} Bi"
    )
    print(
        f"  - Produtividade Média:   {kpis['produtividade_media_mph']:.1f} MPH "
        f"(Com TOS: {kpis['mph_com_tos']:.1f} vs Sem TOS: "
        f"{kpis['mph_sem_tos']:.1f})"
    )
    print(
        f"  - Espera Média Fundeio:  {kpis['espera_fundeio_media_h']:.1f}h "
        f"(Com TOS: {kpis['espera_com_tos_h']:.1f}h vs Sem TOS: "
        f"{kpis['espera_sem_tos_h']:.1f}h)"
    )
    print(
        f"  - Ocupação Pátio Média:  {kpis['ocupacao_patio_media_pct']:.1f}% "
        f"| Re-handling: {kpis['rehandling_medio_pct']:.1f}%"
    )
    print(
        f"  - Dreno Total Evitável:  "
        f"R$ {kpis['dreno_operacional_total_rs'] / 1e6:.2f}M/ano "
        f"(Demurrage: R$ {kpis['custo_demurrage_total_rs'] / 1e6:.2f}M | "
        f"Re-handling: R$ {kpis['custo_rehandling_total_rs'] / 1e6:.2f}M)"
    )
    print(
        f"  - Plano Inteligente:     {sim['mph_projetado']:.1f} MPH | "
        f"Espera {sim['espera_projetada_h']:.1f}h | "
        f"Economia R$ {sim['economia_total_rs'] / 1e6:.2f}M | "
        f"Payback {sim['payback_meses']:.1f}m | ROI {sim['roi_ano1_multiplo']:.2f}x"
    )

    gerar_visualizacoes(df, OUTPUT_DIR)
    print(f"\n[OK] Artefatos exportados com sucesso em: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
