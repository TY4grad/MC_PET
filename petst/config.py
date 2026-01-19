from __future__ import annotations

import math
import os
from dataclasses import dataclass

CARRIER_TIEBREAK: str = "min_i"


def env_float(name: str, default: float | None = None) -> float | None:
    """Read a float from environment variables."""
    v = os.getenv(name)
    if v is None:
        return default
    return float(v)


def env_int(name: str, default: int | None = None) -> int | None:
    """Read an int from environment variables."""
    v = os.getenv(name)
    if v is None:
        return default
    return int(v)


@dataclass(frozen=True)
class Config:
    """Global configuration.

    Values should be filled from thesis v05 section 4.5 when available.
    For safety, key geometry parameters are required.
    """

    # --- Required geometry ---
    ring_radius_m: float
    L_pre_m: float

    # --- Optical/modulator lengths ---
    L_mod_m: float = 2.5  # v05 4.5 representative value

    # --- Timing / sampling ---
    rep_rate_hz: float = 100e6
    n_channels: int = 100
    dt_sample_s: float = 2e-12  # time grid step for waveform/zt plots

    # --- Pulse / dispersion model for z-t visualization ---
    pulse_width_Lpre_s: float | None = None  # Δt_p(L_pre)
    domega_rad_s: float | None = None        # spectral width used to render wedge, optional
    beta2_s2_m: float | None = None          # β2 at ωc, optional

    # --- Modulation model ---
    kappa_tau: float = 0.1

    # --- Physical constants ---
    c_m_s: float = 299_792_458.0
    ng: float = 1.46

    @property
    def dt_pd_s(self) -> float:
        return 1.0 / self.rep_rate_hz

    @property
    def dt_fi_eff_s(self) -> float:
        # effective pulse period seen by modulation
        return self.dt_pd_s / self.n_channels

    @property
    def beta1_s_m(self) -> float:
        # group delay per meter ~ ng/c
        return self.ng / self.c_m_s

    def pulse_width_at_Lpre(self) -> float:
        """Return Δt_p(L_pre).

        Priority:
        1) Explicit pulse_width_Lpre_s
        2) Compute from beta2*domega*L_pre if all present
        """
        if self.pulse_width_Lpre_s is not None:
            return float(self.pulse_width_Lpre_s)
        if self.beta2_s2_m is not None and self.domega_rad_s is not None:
            return abs(self.beta2_s2_m) * abs(self.domega_rad_s) * self.L_pre_m
        raise ValueError(
            "pulse_width_Lpre_s is required unless beta2_s2_m and domega_rad_s are provided"
        )

    def tau_mod_s(self) -> float:
        return self.kappa_tau * self.pulse_width_at_Lpre()

    def T_mod_s(self) -> float:
        # duration until 10% amplitude
        return self.tau_mod_s() * math.log(10.0)


def load_config_from_env() -> Config:
    """Load config from environment variables.

    Required:
      - RING_RADIUS_M
      - L_PRE_M
    Optional:
      - L_MOD_M, REP_RATE_HZ, N_CHANNELS, DT_SAMPLE_S
      - PULSE_WIDTH_LPRE_S
      - DOMEGA_RAD_S, BETA2_S2_M
      - KAPPA_TAU
    """

    R = env_float("RING_RADIUS_M")
    Lpre = env_float("L_PRE_M")
    if R is None or Lpre is None:
        raise ValueError(
            "Missing required env vars: RING_RADIUS_M and L_PRE_M (use v05 4.5 values)"
        )

    return Config(
        ring_radius_m=R,
        L_pre_m=Lpre,
        L_mod_m=float(env_float("L_MOD_M", 2.5)),
        rep_rate_hz=float(env_float("REP_RATE_HZ", 100e6)),
        n_channels=int(env_int("N_CHANNELS", 100) or 100),
        dt_sample_s=float(env_float("DT_SAMPLE_S", 2e-12)),
        pulse_width_Lpre_s=env_float("PULSE_WIDTH_LPRE_S"),
        domega_rad_s=env_float("DOMEGA_RAD_S"),
        beta2_s2_m=env_float("BETA2_S2_M"),
        kappa_tau=env_float("KAPPA_TAU", 0.1),
    )
