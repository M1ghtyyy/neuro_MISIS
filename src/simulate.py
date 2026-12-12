from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

DT = 0.01
WINDOW = 20
C_MIN = 0.4
C_MAX = 8.0
RESIDUAL_LIMIT = 2.5
SEED = 20261212
ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
DEMO_DATA = ROOT / "demo" / "data"


@dataclass(frozen=True)
class EpisodeConfig:
    name: str
    seed: int
    duration: float = 6.0
    cycle: float = 1.0
    inertia: float = 0.055
    stiffness: float = 35.0
    valve_tau: float = 0.04
    torque_scale: float = 1.0
    disturbance: float = 0.0
    disturbance_start: float = 2.0
    disturbance_end: float = 4.0
    stiffness_step: float = 0.0
    inertia_step: float = 0.0
    gyro_drift: float = 0.0
    packet_loss_start: float = -1.0
    packet_loss_duration: float = 0.0


class NumpyMLP:
    def __init__(self, model: MLPRegressor, x_scaler: StandardScaler, y_scaler: StandardScaler):
        self.x_mean = x_scaler.mean_.astype(np.float64)
        self.x_scale = x_scaler.scale_.astype(np.float64)
        self.y_mean = y_scaler.mean_.astype(np.float64)
        self.y_scale = y_scaler.scale_.astype(np.float64)
        self.weights = [w.astype(np.float64) for w in model.coefs_]
        self.biases = [b.astype(np.float64) for b in model.intercepts_]

    def predict(self, x: np.ndarray) -> np.ndarray:
        original_shape = x.shape
        z = (np.atleast_2d(x).astype(np.float64) - self.x_mean) / self.x_scale
        for index, (weight, bias) in enumerate(zip(self.weights, self.biases)):
            z = z @ weight + bias
            if index < len(self.weights) - 1:
                z = np.maximum(z, 0.0)
        result = z[:, 0] * self.y_scale[0] + self.y_mean[0]
        if len(original_shape) == 1:
            return float(result[0])
        return result

    def export(self) -> dict:
        return {
            "architecture": [32, 32, 16, 1],
            "activation": "ReLU",
            "window_samples": WINDOW,
            "sampling_hz": int(1 / DT),
            "inference_hz": 50,
            "x_mean": self.x_mean.tolist(),
            "x_scale": self.x_scale.tolist(),
            "y_mean": self.y_mean.tolist(),
            "y_scale": self.y_scale.tolist(),
            "weights": [w.tolist() for w in self.weights],
            "biases": [b.tolist() for b in self.biases],
        }


def phase_damping_term(phase: np.ndarray | float) -> np.ndarray | float:
    early = np.exp(-0.5 * ((phase - 0.10) / 0.10) ** 2)
    swing = np.exp(-0.5 * ((phase - 0.73) / 0.12) ** 2)
    return 0.35 * early + 0.25 * swing


def base_damping(phase: np.ndarray | float) -> np.ndarray | float:
    nominal = 2.0 * math.sqrt(0.055 * 35.0)
    return nominal + phase_damping_term(phase)


def ideal_damping(phase: float, inertia: float, stiffness: float) -> float:
    return float(np.clip(2.0 * math.sqrt(inertia * stiffness) + phase_damping_term(phase), C_MIN, C_MAX))


def external_torque(t: float, config: EpisodeConfig) -> float:
    phase = (t / config.cycle) % 1.0
    profile = (
        4.0
        + 7.5 * np.sin(2 * np.pi * phase + 0.4)
        + 3.5 * np.sin(4 * np.pi * phase - 0.3)
        + 7.0 * np.exp(-0.5 * ((phase - 0.12) / 0.09) ** 2)
    )
    torque = config.torque_scale * profile
    if config.disturbance_start <= t < config.disturbance_end:
        ramp = min(1.0, (t - config.disturbance_start) / 0.08)
        torque += config.disturbance * ramp
    return float(torque)


def feature_vector(history: list[np.ndarray], phase: float) -> np.ndarray:
    window = np.asarray(history[-WINDOW:], dtype=np.float64)
    features: list[float] = []
    for column in range(6):
        values = window[:, column]
        features.extend([
            values[-1],
            np.mean(values),
            np.std(values),
            np.min(values),
            np.max(values),
        ])
    features.extend([math.sin(2 * math.pi * phase), math.cos(2 * math.pi * phase)])
    return np.asarray(features, dtype=np.float64)


def metrics(time_axis: np.ndarray, theta: np.ndarray, theta_ref: np.ndarray, damping: np.ndarray,
            fallback: np.ndarray, event_time: float | None = None) -> dict:
    error = np.rad2deg(theta_ref - theta)
    rmse = float(np.sqrt(np.mean(error ** 2)))
    mae = float(np.mean(np.abs(error)))
    peak = float(np.max(np.abs(error)))
    p95 = float(np.percentile(np.abs(error), 95))
    damping_change = np.diff(damping) / DT
    result = {
        "rmse_deg": rmse,
        "mae_deg": mae,
        "peak_error_deg": peak,
        "p95_abs_error_deg": p95,
        "rms_damping_rate": float(np.sqrt(np.mean(damping_change ** 2))),
        "fallback_fraction": float(np.mean(fallback)),
        "within_5deg_fraction": float(np.mean(np.abs(error) <= 5.0)),
    }
    if event_time is not None:
        after = time_axis >= event_time
        window = max(1, int(0.10 / DT))
        rolling = np.convolve(error ** 2, np.ones(window) / window, mode="same")
        threshold = 0.75
        recovery = float("nan")
        indices = np.flatnonzero(after & (np.sqrt(rolling) <= threshold))
        for index in indices:
            end = min(len(error), index + int(0.25 / DT))
            if end - index == int(0.25 / DT) and np.all(np.sqrt(rolling[index:end]) <= threshold):
                recovery = float(max(0.0, time_axis[index] - event_time))
                break
        result["recovery_s"] = recovery
        post = time_axis >= event_time
        result["post_event_rmse_deg"] = float(np.sqrt(np.mean(error[post] ** 2)))
    return result


def damping_metrics(result: dict, config: EpisodeConfig) -> dict:
    ideal = np.zeros(len(result["time"]))
    for index, t in enumerate(result["time"]):
        inertia = config.inertia
        stiffness = config.stiffness
        if t >= config.disturbance_start:
            inertia *= 1.0 + config.inertia_step
            stiffness *= 1.0 + config.stiffness_step
        ideal[index] = ideal_damping(result["phase"][index], inertia, stiffness)
    error = result["damping"] - ideal
    output = {"damping_rmse": float(np.sqrt(np.mean(error ** 2)))}
    if config.name != "nominal":
        after = result["time"] >= config.disturbance_start
        output["post_event_damping_rmse"] = float(np.sqrt(np.mean(error[after] ** 2)))
    return output


def simulate(config: EpisodeConfig, controller: str, model: NumpyMLP | None = None,
             collect: bool = False, group_id: int = 0) -> tuple[dict, list, list, list]:
    rng = np.random.default_rng(config.seed)
    count = int(config.duration / DT) + 1
    time_axis = np.arange(count) * DT
    arrays = {
        key: np.zeros(count, dtype=np.float64)
        for key in [
            "theta", "omega", "damping", "theta_ref", "omega_ref", "torque", "c_target",
            "c_command", "fallback", "innovation", "packet_age", "feature_ood", "load",
            "acceleration", "theta_measured", "omega_measured", "phase",
        ]
    }
    phase = 0.0
    arrays["damping"][0] = float(base_damping(phase))
    integral = 0.0
    previous_c = arrays["damping"][0]
    previous_theta_measurement = 0.0
    previous_omega = 0.0
    nn_command = float(base_damping(phase))
    nn_residual = 0.0
    fault_run = 0
    ood_run = 0
    history: list[np.ndarray] = []
    frozen_observation: np.ndarray | None = None
    last_packet_time = 0.0
    features_out: list = []
    targets_out: list = []
    groups_out: list = []

    for k, t in enumerate(time_axis):
        phase = (float(t) / config.cycle) % 1.0
        if k == 0:
            arrays["phase"][k] = phase
            arrays["c_command"][k] = arrays["damping"][k]
            arrays["c_target"][k] = arrays["damping"][k]
        theta = arrays["theta"][k]
        omega = arrays["omega"][k]
        damping = arrays["damping"][k]
        theta_ref = arrays["theta_ref"][k]
        omega_ref = arrays["omega_ref"][k]
        torque = external_torque(float(t), config)
        stiffness = config.stiffness
        inertia = config.inertia
        if t >= config.disturbance_start:
            stiffness *= 1.0 + config.stiffness_step
            inertia *= 1.0 + config.inertia_step

        theta_measurement = theta + rng.normal(0.0, 0.0007)
        theta_derivative = (theta_measurement - previous_theta_measurement) / DT if k else omega_ref
        previous_theta_measurement = theta_measurement
        drift = config.gyro_drift * max(0.0, t - config.disturbance_start) if t >= config.disturbance_start else 0.0
        omega_measurement = omega + drift + rng.normal(0.0, 0.012)
        acceleration = (omega - previous_omega) / DT if k else 0.0
        load = max(0.0, 1.0 + torque / 18.0) + rng.normal(0.0, 0.025)
        previous_omega = omega
        innovation = abs(omega_measurement - theta_derivative)

        in_packet_loss = config.packet_loss_start <= t < config.packet_loss_start + config.packet_loss_duration
        observation = np.array([
            theta_measurement - theta_ref,
            omega_measurement - omega_ref,
            omega_measurement,
            load,
            acceleration,
            damping,
        ])
        if in_packet_loss:
            if frozen_observation is None:
                frozen_observation = observation.copy()
            observation = frozen_observation.copy()
        else:
            frozen_observation = None
            last_packet_time = float(t)
        packet_age = max(0.0, t - last_packet_time)
        history.append(observation)

        oracle = ideal_damping(phase, inertia, stiffness)
        scheduled = float(base_damping(phase))
        residual_target = float(np.clip(oracle - scheduled, -RESIDUAL_LIMIT, RESIDUAL_LIMIT))

        current_features = feature_vector(history, phase) if len(history) >= WINDOW else None
        feature_ood = False
        if current_features is not None and model is not None:
            z = np.abs((current_features - model.x_mean) / model.x_scale)
            feature_ood = bool(np.max(z) > 10.0)

        if innovation > 0.24:
            fault_run += 1
        else:
            fault_run = max(0, fault_run - 1)
        if feature_ood:
            ood_run += 1
        else:
            ood_run = max(0, ood_run - 1)
        fault = fault_run >= 5
        stale = packet_age > 0.045
        ood = ood_run >= 5
        fallback = bool(fault or stale) if controller == "neural" else False

        if collect and current_features is not None and k % 2 == 0 and k > WINDOW:
            features_out.append(current_features)
            targets_out.append(residual_target)
            groups_out.append(group_id)

        if k % 2 == 0 or controller != "neural":
            if controller == "baseline":
                nn_command = scheduled
            elif controller == "oracle":
                nn_command = float(np.clip(scheduled + residual_target, C_MIN, C_MAX))
            elif controller == "neural":
                if model is None:
                    raise ValueError("Neural controller requires a model")
                if fallback:
                    nn_residual = 0.0
                    nn_command = scheduled
                elif current_features is not None:
                    raw_residual = float(np.clip(model.predict(current_features), -RESIDUAL_LIMIT, RESIDUAL_LIMIT))
                    if abs(raw_residual) < 0.10:
                        raw_residual = 0.0
                    nn_residual = 0.40 * nn_residual + 0.60 * raw_residual
                    nn_command = float(np.clip(scheduled + nn_residual, C_MIN, C_MAX))
            else:
                raise ValueError(controller)
        c_target = scheduled if fallback else nn_command
        if controller == "baseline":
            c_target = scheduled

        c_error = c_target - damping
        proposed_integral = integral + c_error * DT
        c_actuator = damping + 0.85 * c_error + 3.0 * proposed_integral - 0.002 * (damping - previous_c) / DT
        c_actuator = float(np.clip(c_actuator, C_MIN, C_MAX))
        if (C_MIN < c_actuator < C_MAX) or (c_actuator == C_MIN and c_error > 0) or (c_actuator == C_MAX and c_error < 0):
            integral = float(np.clip(proposed_integral, -2.0, 2.0))
        previous_c = damping

        arrays["theta_ref"][k] = theta_ref
        arrays["omega_ref"][k] = omega_ref
        arrays["torque"][k] = torque
        arrays["c_target"][k] = c_target
        arrays["c_command"][k] = c_actuator
        arrays["fallback"][k] = float(fallback)
        arrays["innovation"][k] = innovation
        arrays["packet_age"][k] = packet_age
        arrays["feature_ood"][k] = float(feature_ood)
        arrays["load"][k] = load
        arrays["acceleration"][k] = acceleration
        arrays["theta_measured"][k] = theta_measurement
        arrays["omega_measured"][k] = omega_measurement
        arrays["phase"][k] = phase

        if k < count - 1:
            alpha = (torque - stiffness * theta - damping * omega) / inertia
            next_omega = omega + DT * alpha
            arrays["omega"][k + 1] = next_omega
            arrays["theta"][k + 1] = theta + DT * next_omega
            arrays["damping"][k + 1] = damping + DT * (c_actuator - damping) / config.valve_tau
            reference_alpha = (torque - stiffness * theta_ref - oracle * omega_ref) / inertia
            next_reference_omega = omega_ref + DT * reference_alpha
            arrays["omega_ref"][k + 1] = next_reference_omega
            arrays["theta_ref"][k + 1] = theta_ref + DT * next_reference_omega

    result = {"time": time_axis, **arrays}
    return result, features_out, targets_out, groups_out


def train_model() -> tuple[NumpyMLP, MLPRegressor, dict]:
    features: list = []
    targets: list = []
    groups: list = []
    configs: list[EpisodeConfig] = []
    for index in range(48):
        rng = np.random.default_rng(SEED + index)
        config = EpisodeConfig(
            name=f"train_{index:02d}",
            seed=SEED + index,
            duration=5.0,
            cycle=float(rng.uniform(0.88, 1.14)),
            inertia=float(rng.uniform(0.045, 0.068)),
            stiffness=float(rng.uniform(27.0, 45.0)),
            valve_tau=float(rng.uniform(0.03, 0.055)),
            torque_scale=float(rng.uniform(0.80, 1.22)),
            disturbance=float(rng.uniform(-13.0, 13.0)),
            disturbance_start=float(rng.uniform(1.4, 2.4)),
            disturbance_end=float(rng.uniform(3.3, 4.5)),
            stiffness_step=float(rng.uniform(-0.20, 0.70)),
            inertia_step=float(rng.uniform(-0.15, 0.50)),
        )
        configs.append(config)
        controller = "baseline" if index % 2 == 0 else "oracle"
        _, x, y, g = simulate(config, controller, collect=True, group_id=index)
        features.extend(x)
        targets.extend(y)
        groups.extend(g)

    def fit_current():
        x = np.asarray(features)
        y = np.asarray(targets).reshape(-1, 1)
        groups_array = np.asarray(groups)
        train_mask = groups_array % 4 != 0
        x_train, y_train = x[train_mask], y[train_mask]
        x_scaler = StandardScaler().fit(x_train)
        y_scaler = StandardScaler().fit(y_train)
        sklearn_model = MLPRegressor(
            hidden_layer_sizes=(32, 16),
            activation="relu",
            solver="adam",
            alpha=0.0005,
            batch_size=256,
            learning_rate_init=0.001,
            max_iter=400,
            early_stopping=True,
            validation_fraction=0.15,
            n_iter_no_change=18,
            random_state=SEED,
        )
        sklearn_model.fit(x_scaler.transform(x_train), y_scaler.transform(y_train).ravel())
        numpy_model = NumpyMLP(sklearn_model, x_scaler, y_scaler)
        prediction = numpy_model.predict(x_train)
        target = y_train.ravel()
        info = {
            "samples": int(len(x)),
            "train_samples": int(len(x_train)),
            "episodes": len(configs),
            "group_split": "complete episodes with group id mod 4 = 0 excluded from fitting",
            "iterations": int(sklearn_model.n_iter_),
            "train_rmse_residual": float(np.sqrt(np.mean((prediction - target) ** 2))),
            "train_r2_residual": float(1 - np.sum((prediction - target) ** 2) / np.sum((target - np.mean(target)) ** 2)),
            "loss_curve": sklearn_model.loss_curve_,
        }
        return numpy_model, sklearn_model, info

    numpy_model, sklearn_model, info = fit_current()
    for aggregation_round in range(2):
        for index in range(24):
            group_id = 48 + aggregation_round * 24 + index
            rng = np.random.default_rng(SEED + 5000 * (aggregation_round + 1) + index)
            config = EpisodeConfig(
                name=f"aggregation_{aggregation_round}_{index:02d}",
                seed=SEED + 5000 * (aggregation_round + 1) + index,
                duration=5.0,
                cycle=float(rng.uniform(0.88, 1.14)),
                inertia=float(rng.uniform(0.045, 0.068)),
                stiffness=float(rng.uniform(27.0, 45.0)),
                valve_tau=float(rng.uniform(0.03, 0.055)),
                torque_scale=float(rng.uniform(0.80, 1.22)),
                disturbance=float(rng.uniform(-13.0, 13.0)),
                disturbance_start=float(rng.uniform(1.4, 2.4)),
                disturbance_end=float(rng.uniform(3.3, 4.5)),
                stiffness_step=float(rng.uniform(-0.20, 0.70)),
                inertia_step=float(rng.uniform(-0.15, 0.50)),
            )
            configs.append(config)
            _, x_new, y_new, g_new = simulate(config, "neural", model=numpy_model, collect=True, group_id=group_id)
            features.extend(x_new)
            targets.extend(y_new)
            groups.extend(g_new)
        numpy_model, sklearn_model, info = fit_current()

    info["aggregation_rounds"] = 2
    info["episodes"] = len(configs)
    return numpy_model, sklearn_model, info


def evaluate(model: NumpyMLP) -> tuple[dict, dict]:
    scenarios = [
        EpisodeConfig("nominal", 9101, torque_scale=1.0),
        EpisodeConfig("load_step", 9102, disturbance=5.0, inertia_step=0.50, disturbance_start=2.0, disturbance_end=4.5),
        EpisodeConfig("terrain_change", 9103, disturbance=3.0, stiffness_step=0.65, disturbance_start=2.0, disturbance_end=4.5),
        EpisodeConfig("sensor_drift", 9104, disturbance=3.0, inertia_step=0.35, gyro_drift=0.75, disturbance_start=2.0, disturbance_end=4.5),
        EpisodeConfig("packet_loss", 9105, disturbance=3.0, inertia_step=0.35, disturbance_start=2.0, disturbance_end=4.5,
                      packet_loss_start=2.5, packet_loss_duration=0.16),
    ]
    summaries: dict = {}
    series: dict = {}
    for config in scenarios:
        summaries[config.name] = {}
        series[config.name] = {}
        for controller in ["baseline", "neural"]:
            result, _, _, _ = simulate(config, controller, model=model)
            event = config.disturbance_start if config.name != "nominal" else None
            summary = metrics(result["time"], result["theta"], result["theta_ref"], result["damping"],
                              result["fallback"], event_time=event)
            summary.update(damping_metrics(result, config))
            if config.name == "sensor_drift":
                detected = np.flatnonzero(result["fallback"] > 0)
                summary["fault_detection_s"] = float(result["time"][detected[0]] - config.disturbance_start) if len(detected) else None
            if config.name == "packet_loss":
                detected = np.flatnonzero(result["fallback"] > 0)
                summary["stale_detection_s"] = float(result["time"][detected[0]] - config.packet_loss_start) if len(detected) else None
            summaries[config.name][controller] = summary
            series[config.name][controller] = result
    return summaries, series


def repeated_evaluation(model: NumpyMLP) -> dict:
    output: dict = {}
    for kind in ["nominal", "load_step", "terrain_change"]:
        per_controller: dict = {"baseline": [], "neural": []}
        for index in range(20):
            rng = np.random.default_rng(12000 + index)
            common = dict(
                name=f"{kind}_{index}",
                seed=12000 + index,
                duration=5.0,
                cycle=float(rng.uniform(0.94, 1.07)),
                inertia=float(rng.uniform(0.050, 0.062)),
                stiffness=float(rng.uniform(31.0, 40.0)),
                valve_tau=float(rng.uniform(0.035, 0.047)),
                torque_scale=float(rng.uniform(0.93, 1.08)),
            )
            if kind == "load_step":
                config = EpisodeConfig(**common, disturbance=5.0, inertia_step=0.50,
                                       disturbance_start=2.0, disturbance_end=4.5)
            elif kind == "terrain_change":
                config = EpisodeConfig(**common, disturbance=3.0, stiffness_step=0.65,
                                       disturbance_start=2.0, disturbance_end=4.5)
            else:
                config = EpisodeConfig(**common)
            for controller in per_controller:
                result, _, _, _ = simulate(config, controller, model=model)
                summary = metrics(result["time"], result["theta"], result["theta_ref"], result["damping"],
                                  result["fallback"], event_time=2.0 if kind != "nominal" else None)
                summary.update(damping_metrics(result, config))
                per_controller[controller].append(summary)
        output[kind] = {}
        for controller, rows in per_controller.items():
            output[kind][controller] = {}
            for metric in ["rmse_deg", "post_event_rmse_deg", "peak_error_deg", "p95_abs_error_deg", "recovery_s",
                           "damping_rmse", "post_event_damping_rmse"]:
                if kind == "nominal" and metric in ["post_event_rmse_deg", "recovery_s", "post_event_damping_rmse"]:
                    continue
                values = np.array([row[metric] for row in rows], dtype=float)
                finite = values[np.isfinite(values)]
                mean = float(np.mean(finite)) if len(finite) else None
                ci = float(1.96 * np.std(finite, ddof=1) / np.sqrt(len(finite))) if len(finite) > 1 else None
                output[kind][controller][metric] = {
                    "mean": mean,
                    "ci95": ci,
                    "n": int(len(finite)),
                    "missing": int(len(values) - len(finite)),
                }
    return output


def measure_inference(model: NumpyMLP) -> dict:
    rng = np.random.default_rng(77)
    samples = rng.normal(size=(256, 32))
    for _ in range(100):
        model.predict(samples[0])
    durations = []
    for index in range(1000):
        start = time.perf_counter_ns()
        model.predict(samples[index % len(samples)])
        durations.append((time.perf_counter_ns() - start) / 1e6)
    return {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "p50_ms": float(np.percentile(durations, 50)),
        "p95_ms": float(np.percentile(durations, 95)),
        "p99_ms": float(np.percentile(durations, 99)),
        "note": "NumPy inference on the development host, not an embedded-controller benchmark",
    }


def compact_series(result: dict) -> dict:
    indices = np.arange(0, len(result["time"]), 2)
    output = {"time": np.round(result["time"][indices], 3).tolist()}
    keys = [
        "theta", "theta_ref", "omega", "damping", "torque", "c_target", "fallback",
        "innovation", "packet_age", "load", "acceleration", "phase",
    ]
    for key in keys:
        values = result[key][indices]
        if key in ["theta", "theta_ref"]:
            values = np.rad2deg(values)
        output[key] = np.round(values, 5).tolist()
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-repeated", action="store_true")
    args = parser.parse_args()
    ASSETS.mkdir(parents=True, exist_ok=True)
    DEMO_DATA.mkdir(parents=True, exist_ok=True)
    model, sklearn_model, training = train_model()
    summaries, series = evaluate(model)
    repeated = {} if args.skip_repeated else repeated_evaluation(model)
    inference = measure_inference(model)
    model_json = json.dumps(model.export(), ensure_ascii=False, indent=2)
    digest = hashlib.sha256(model_json.encode("utf-8")).hexdigest()
    metadata = {
        "seed": SEED,
        "model_sha256": digest,
        "simulation_dt_s": DT,
        "window_s": WINDOW * DT,
        "controller_hz": 100,
        "inference_hz": 50,
        "damping_limits": [C_MIN, C_MAX],
        "residual_limit": RESIDUAL_LIMIT,
        "recovery_tolerance_deg": 0.75,
        "storage_estimate": {
            "payload_kb_s": 7.2,
            "mb_per_hour": 25.92,
            "buffer_15min_mb": 6.48,
            "note": "100 Hz, six IMU channels, four state channels, four command channels, timestamps and quality flags",
        },
        "training": training,
        "inference": inference,
        "model_status": "educational simulation; not a clinical or commercial prosthesis result",
    }
    (ASSETS / "model.json").write_text(model_json, encoding="utf-8")
    (ASSETS / "training.json").write_text(json.dumps(training, ensure_ascii=False, indent=2), encoding="utf-8")
    (ASSETS / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    (ASSETS / "metrics.json").write_text(json.dumps({"representative": summaries, "repeated": repeated},
                                                     ensure_ascii=False, indent=2, allow_nan=True), encoding="utf-8")
    demo = {
        "metadata": metadata,
        "scenarios": {
            name: {
                "metrics": summaries[name],
                "baseline": compact_series(series[name]["baseline"]),
                "neural": compact_series(series[name]["neural"]),
            }
            for name in summaries
        },
    }
    (DEMO_DATA / "scenarios.json").write_text(json.dumps(demo, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    digest = hashlib.sha256((ASSETS / "model.json").read_bytes()).hexdigest()
    print(json.dumps({"training": training, "representative": summaries, "repeated": repeated,
                      "inference": inference, "model_sha256": digest}, ensure_ascii=False, indent=2, allow_nan=True))


if __name__ == "__main__":
    main()
