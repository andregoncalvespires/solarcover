"""Prédio vizinho como parede de topo plano, em qualquer ângulo em relação à fachada.

Vista lateral, ``L`` é a distância horizontal, ao longo da direção do sol, entre a
cortina e o plano da parede, e ``H`` a altura do topo::

                       topo (L, H)
                          ■──────── raio rasante ao topo, em direção ao sol
                          █
    cortina               █
         │                █
    piso ┴────────────────█

A parede tem normal de azimute ``ν = fachada + rotação`` e fica a ``d`` da cortina
medido nessa normal.  Para o sol no azimute ``a``, o raio horizontal chega ao plano da
parede depois de ``L = d / cos(a − ν)``; um raio que cruza a cortina na altura ``z``
estaria então na altura ``z + L·tan(elev)`` e passa por cima do prédio se isso for
``>= H``.  Logo a sombra do prédio cobre a cortina até

    z_sombra = H − L·tan(elev)

e acima dessa altura o sol entra.  Com a parede paralela à fachada (rotação 0),
``L·tan(elev) = d·tan(elev) / cos(Δ)``, a tangente do ângulo de perfil.  Se
``z_sombra <= 0`` o prédio não faz sombra na cortina; se passa da viga, a sombra cobre
todo o vão.  Se ``cos(a − ν) <= 0`` o sol está do lado de trás da parede e ela não
sombreia nada.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

_MIN_COSINE = 0.05
"""Abaixo disso o sol é rasante ao plano da parede e a distância explode."""


@dataclass(frozen=True, slots=True)
class Building:
    """Parede vizinha que faz sombra na cortina."""

    distance_cm: float = 0.0
    """Distância entre a cortina e o plano da parede, medida na normal da parede."""
    height_cm: float = 0.0
    """Altura do topo do prédio acima do piso de referência da cortina."""
    rotation: float = 0.0
    """Ângulo (°) da normal da parede em relação à normal da fachada; 0 = paralela."""
    azimuth_from: float = 0.0
    """Início da faixa de azimutes em que o prédio é visto da cortina (= fim: sem limite)."""
    azimuth_to: float = 0.0
    """Fim da faixa (a ordem dos dois azimutes não importa; ver ``covers``)."""

    @property
    def configured(self) -> bool:
        """Só vale com distância e altura positivas."""
        return self.distance_cm > 0 and self.height_cm > 0

    def covers(self, azimuth: float) -> bool:
        """O sol, neste azimute, está atrás do prédio?

        Azimutes de início e fim iguais (o padrão, 0 e 0) significam sem limite: a
        parede é suposta ao longo de toda a fachada, e o ângulo do sol já faz a sombra
        sumir quando ele fica muito oblíquo.

        A faixa é sempre o arco menor (até 180°) entre os dois azimutes: um prédio
        não ocupa mais que meia volta da vista, então início e fim trocados de lugar
        dão o mesmo resultado, e uma faixa como 350° a 10° cruza o norte.
        """
        if not self.configured:
            return False
        if self.azimuth_from % 360.0 == self.azimuth_to % 360.0:
            return True  # sem limite de azimute: a parede vale para toda a fachada
        start, end = self.azimuth_from % 360.0, self.azimuth_to % 360.0
        if (end - start) % 360.0 > 180.0:
            start, end = end, start
        return (azimuth - start) % 360.0 <= (end - start) % 360.0

    def shadow_height(
        self, *, azimuth: float, elevation: float, facade_azimuth: float
    ) -> float | None:
        """Altura (cm) até onde a sombra cobre a cortina (``<= 0`` se não há sombra).

        ``None`` quando o sol está atrás do plano da parede (ela não faz sombra).
        """
        cosine = math.cos(math.radians(azimuth - (facade_azimuth + self.rotation)))
        if cosine <= _MIN_COSINE:
            return None
        reach = self.distance_cm / cosine
        return self.height_cm - reach * math.tan(math.radians(min(elevation, 89.9)))
