import numpy as np
from scipy import stats


def ejecutar_t_student(
    tipo_prueba: str,
    muestra_1: list,
    muestra_2: list,
    alfa: float,
    varianzas_iguales: bool,
    cola: str,
) -> dict:
    x = np.array(muestra_1, dtype=float)
    y = np.array(muestra_2, dtype=float)

    if not (np.all(np.isfinite(x)) and np.all(np.isfinite(y))):
        raise ValueError("Las muestras no pueden contener valores NaN o infinitos.")

    n1, n2 = len(x), len(y)
    mean1, mean2 = float(np.mean(x)), float(np.mean(y))
    std1, std2 = float(np.std(x, ddof=1)), float(np.std(y, ddof=1))

    if tipo_prueba == "independientes":
        if std1 == 0.0 and std2 == 0.0:
            raise ValueError("Ambas muestras tienen varianza cero; no es posible calcular el estadístico t.")

        res = stats.ttest_ind(x, y, equal_var=varianzas_iguales, alternative=cola)
        t_stat = float(res.statistic)
        p_val = float(res.pvalue)

        if varianzas_iguales:
            df = float(n1 + n2 - 2)
            metodo = "t de Student (muestras independientes, varianzas iguales)"
        else:
            s1_sq, s2_sq = std1 ** 2, std2 ** 2
            num = (s1_sq / n1 + s2_sq / n2) ** 2
            den = ((s1_sq / n1) ** 2) / (n1 - 1) + ((s2_sq / n2) ** 2) / (n2 - 1)
            df = float(num / den) if den != 0 else float(n1 + n2 - 2)
            metodo = "t de Welch (muestras independientes, varianzas desiguales)"

        diferencia_medias = mean1 - mean2
    else:
        diffs = x - y
        if float(np.std(diffs, ddof=1)) == 0.0:
            raise ValueError("Las diferencias entre los pares son constantes (varianza cero).")

        res = stats.ttest_rel(x, y, alternative=cola)
        t_stat = float(res.statistic)
        p_val = float(res.pvalue)
        df = float(n1 - 1)
        diferencia_medias = float(np.mean(diffs))
        metodo = "t de Student (muestras dependientes / pareadas)"

    rechazar_h0 = p_val < alfa
    conclusion = (
        f"Se rechaza H0 (p = {p_val:.6f} < α = {alfa}). Existe evidencia estadística de diferencia significativa."
        if rechazar_h0
        else f"No se rechaza H0 (p = {p_val:.6f} >= α = {alfa}). No existe evidencia suficiente de diferencia significativa."
    )

    return {
        "metodo": metodo,
        "estadistico_t": round(t_stat, 6),
        "p_valor": round(p_val, 6),
        "grados_libertad": round(df, 4),
        "alfa": alfa,
        "cola": cola,
        "decision": "Rechazar H0" if rechazar_h0 else "No rechazar H0",
        "conclusion": conclusion,
        "estadisticos_descriptivos": {
            "muestra_1": {"n": n1, "media": round(mean1, 4), "desv_est": round(std1, 4)},
            "muestra_2": {"n": n2, "media": round(mean2, 4), "desv_est": round(std2, 4)},
            "diferencia_medias": round(diferencia_medias, 4),
        },
    }