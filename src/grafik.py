import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .kurallar import KURAL_ADLARI, KURAL_SIRASI

RENK = {
    "sadece_fso": "#257de0",
    "sadece_rf": "#f47230",
    "tek_esik": "#00b894",
    "cift_esik": "#f2a600",
    "cift_esik_kf": "#ee7fac",
    "cift_esik_kf_mrc": "#008a17",
}
ISARET = {"sadece_fso": "o", "sadece_rf": "s", "tek_esik": "^",
          "cift_esik": "D", "cift_esik_kf": "v", "cift_esik_kf_mrc": "P"}
YAZI = "#191919"
IKINCIL = "#666666"
NOT = "Model sonucu (Monte Carlo simülasyonu), gerçek ölçüm değildir."

plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "axes.edgecolor": IKINCIL, "axes.labelcolor": YAZI, "xtick.color": IKINCIL,
    "ytick.color": IKINCIL, "axes.grid": True, "grid.color": "#e6e6e6",
    "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "lines.linewidth": 2, "lines.markersize": 6,
    "savefig.dpi": 200, "savefig.bbox": "tight",
})


def yeni_sekil(genislik=6.5, yukseklik=3.8, **kw):
    return plt.subplots(figsize=(genislik, yukseklik), **kw)


def kaydet(fig, yol, not_metni=NOT):
    import textwrap
    genislik_in = fig.get_size_inches()[0]
    satir = max(60, int(genislik_in * 17))
    not_metni = "\n".join(textwrap.wrap(not_metni, satir))
    fig.text(0.01, -0.06, not_metni, fontsize=7, color=IKINCIL, ha="left", va="top")
    fig.savefig(yol)
    plt.close(fig)


def kural_noktalari(ax, ozet, kategori, siralama, olcut, kurallar=None, etiketler=None,
                    log=False):
    import numpy as np
    kurallar = kurallar or KURAL_SIRASI
    w = 0.8 / len(kurallar)
    for i, kr in enumerate(kurallar):
        alt = ozet[ozet.kural == kr].set_index(kategori).reindex(siralama)
        x = np.arange(len(siralama)) - 0.4 + w * (i + 0.5)
        y = alt[olcut].values
        hata = alt.get(olcut + "_gA95")
        ax.errorbar(x, y, yerr=None if hata is None else hata.values, fmt=ISARET[kr], ms=6,
                    color=RENK[kr], ecolor=RENK[kr], elinewidth=1, capsize=0,
                    label=KURAL_ADLARI[kr])
    ax.set_xticks(range(len(siralama)), etiketler or siralama)
    if log:
        ax.set_yscale("log")


def kural_cizgileri(ax, ozet, x, olcut, kurallar=None, log=False):
    kurallar = kurallar or KURAL_SIRASI
    for kr in kurallar:
        alt = ozet[ozet.kural == kr].sort_values(x)
        ax.plot(alt[x], alt[olcut], marker=ISARET[kr], color=RENK[kr], label=KURAL_ADLARI[kr])
        if olcut + "_gA95" in alt:
            ax.fill_between(alt[x], alt[olcut] - alt[olcut + "_gA95"],
                            alt[olcut] + alt[olcut + "_gA95"], color=RENK[kr], alpha=0.15, lw=0)
    if log:
        ax.set_yscale("log")


def ortak_lejant(fig, ax, ncol=3, baslik=None):
    fig.tight_layout(w_pad=2.0)
    h, l = ax.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=ncol, fontsize=8)
    if baslik:
        fig.suptitle(baslik, y=1.24, fontsize=10, fontweight="bold")


__all__ = ["RENK", "ISARET", "KURAL_ADLARI", "KURAL_SIRASI", "yeni_sekil", "kaydet", "plt",
           "kural_noktalari", "kural_cizgileri", "ortak_lejant"]
