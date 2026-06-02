"""三体引力问题数值积分服务（design.md 3.5 + 七节硬约束）。

**必须使用辛积分器**（symplectic integrator）以保证长时间能量守恒，
严禁退化为普通 RK——否则混沌区轨道虚假弥散、能量漂移。
本模块实现：
- 速度 Verlet（二阶辛，leapfrog 等价）
- 四阶 Yoshida（由三段 Verlet 复合，更高精度可选）

含引力软化（softening）防止近距离奇点导致数值爆炸。
提供：轨迹积分、微扰对比、庞加莱截面、随机周期轨道搜索。
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

G = 1.0  # 归一化引力常数
_SOFTENING = 1e-3  # 软化长度平方的基准，防奇点

# Yoshida 四阶系数
_W1 = 1.0 / (2.0 - 2.0 ** (1.0 / 3.0))
_W0 = -(2.0 ** (1.0 / 3.0)) * _W1


def _accelerations(
    pos: NDArray[np.float64], masses: NDArray[np.float64], soft2: float
) -> NDArray[np.float64]:
    """计算 N 体引力加速度，返回 [N,3]。带软化项防奇点。"""
    n = len(masses)
    acc = np.zeros((n, 3), dtype=np.float64)
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            d = pos[j] - pos[i]
            r2 = float(d @ d) + soft2
            inv_r3 = r2 ** (-1.5)
            acc[i] += G * masses[j] * d * inv_r3
    return acc


def _energy(
    pos: NDArray[np.float64],
    vel: NDArray[np.float64],
    masses: NDArray[np.float64],
    soft2: float,
) -> float:
    """系统总能量 = 动能 + 引力势能（带软化）。"""
    ke = 0.5 * float(np.sum(masses[:, None] * vel * vel))
    pe = 0.0
    n = len(masses)
    for i in range(n):
        for j in range(i + 1, n):
            d = pos[j] - pos[i]
            r = float(np.sqrt(d @ d + soft2))
            pe -= G * masses[i] * masses[j] / r
    return ke + pe


def _verlet_step(
    pos: NDArray[np.float64],
    vel: NDArray[np.float64],
    acc: NDArray[np.float64],
    masses: NDArray[np.float64],
    dt: float,
    soft2: float,
) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.float64]]:
    """单步速度 Verlet（辛积分）。返回新的 (pos, vel, acc)。"""
    vel_half = vel + 0.5 * dt * acc
    pos_new = pos + dt * vel_half
    acc_new = _accelerations(pos_new, masses, soft2)
    vel_new = vel_half + 0.5 * dt * acc_new
    return pos_new, vel_new, acc_new


def integrate(
    masses: list[float],
    positions: list[list[float]],
    velocities: list[list[float]],
    steps: int,
    dt: float,
    method: str = "verlet",
    record_every: int = 1,
) -> dict[str, object]:
    """辛积分 N 体引力系统。

    Args:
        masses: 各天体质量 [m1,m2,...]。
        positions: 初始位置 [[x,y,z],...]。
        velocities: 初始速度 [[vx,vy,vz],...]。
        steps: 积分步数。
        dt: 时间步长。
        method: "verlet"（二阶）或 "yoshida"（四阶）。
        record_every: 每隔多少步记录一帧（降采样）。

    Returns:
        {
          trajectories: [body][frame][xyz],
          times: [...],
          energy: [...],          # 各帧总能量
          energy_drift: float,    # 相对初始能量的最大漂移
        }
    """
    m = np.asarray(masses, dtype=np.float64)
    pos = np.asarray(positions, dtype=np.float64)
    vel = np.asarray(velocities, dtype=np.float64)
    n = len(m)
    soft2 = _SOFTENING

    e0 = _energy(pos, vel, m, soft2)
    acc = _accelerations(pos, m, soft2)

    n_frames = steps // record_every + 1
    traj = np.zeros((n, n_frames, 3), dtype=np.float64)
    times = np.zeros(n_frames, dtype=np.float64)
    energy = np.zeros(n_frames, dtype=np.float64)

    frame = 0
    traj[:, 0] = pos
    energy[0] = e0

    for s in range(1, steps + 1):
        if method == "yoshida":
            pos, vel, acc = _yoshida_step(pos, vel, acc, m, dt, soft2)
        else:
            pos, vel, acc = _verlet_step(pos, vel, acc, m, dt, soft2)

        if s % record_every == 0 and frame + 1 < n_frames:
            frame += 1
            traj[:, frame] = pos
            times[frame] = s * dt
            energy[frame] = _energy(pos, vel, m, soft2)

    used = frame + 1
    e_series = energy[:used]
    drift = float(np.max(np.abs(e_series - e0)) / (abs(e0) + 1e-12))

    return {
        "trajectories": traj[:, :used].tolist(),
        "times": times[:used].tolist(),
        "energy": e_series.tolist(),
        "energy_drift": drift,
    }


def _yoshida_step(
    pos: NDArray[np.float64],
    vel: NDArray[np.float64],
    acc: NDArray[np.float64],
    masses: NDArray[np.float64],
    dt: float,
    soft2: float,
) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.float64]]:
    """四阶 Yoshida：三段不同步长的 Verlet 复合（更高精度的辛积分）。"""
    for w in (_W1, _W0, _W1):
        pos, vel, acc = _verlet_step(pos, vel, acc, masses, w * dt, soft2)
    return pos, vel, acc


def perturb_compare(
    masses: list[float],
    positions: list[list[float]],
    velocities: list[list[float]],
    steps: int,
    dt: float,
    delta: float = 1e-5,
    method: str = "verlet",
    record_every: int = 1,
) -> dict[str, object]:
    """微扰对比沙盒（design.md 3.5）。

    复制初始状态并对第一个天体的位置施加 delta 微扰，并行积分两套系统，
    返回两条轨迹与逐帧欧氏距离（用于「可预测性丧失时间 / Lyapunov 时间」展示）。
    """
    base = integrate(masses, positions, velocities, steps, dt, method, record_every)

    pert_pos = [list(p) for p in positions]
    pert_pos[0] = [pert_pos[0][0] + delta, pert_pos[0][1], pert_pos[0][2]]
    pert = integrate(masses, pert_pos, velocities, steps, dt, method, record_every)

    # 逐帧两系统全体天体的位置差范数（取所有天体的均方根）
    bt = np.asarray(base["trajectories"])  # [n, frames, 3]
    pt = np.asarray(pert["trajectories"])
    f = min(bt.shape[1], pt.shape[1])
    diff = bt[:, :f] - pt[:, :f]
    dist = np.sqrt(np.sum(diff * diff, axis=(0, 2)))  # [frames]

    return {
        "base": base,
        "perturbed": pert,
        "distance": dist.tolist(),
        "times": base["times"][:f],
        "delta": delta,
    }


# ---- 预置轨道 ----

def figure_eight() -> dict[str, object]:
    """经典 8 字形三体周期轨道（Chenciner-Montgomery, 等质量）。"""
    # 已知的 8 字初值（质量均为 1）
    x = 0.97000436
    y = -0.24308753
    vx = 0.4662036850
    vy = 0.4323657300
    return {
        "masses": [1.0, 1.0, 1.0],
        "positions": [[x, y, 0.0], [-x, -y, 0.0], [0.0, 0.0, 0.0]],
        "velocities": [
            [vx, vy, 0.0],
            [vx, vy, 0.0],
            [-2 * vx, -2 * vy, 0.0],
        ],
    }


def search_orbits(
    n_trials: int,
    steps: int,
    dt: float,
    seed_base: float = 0.5,
) -> list[dict[str, object]]:
    """随机探索候选（准）周期轨道（design.md 3.5 随机探索）。

    以一组确定性扰动的初值批量短积分，挑选能量漂移小且回归初值的候选。
    无随机依赖（用 seed_base 派生确定性偏移，保证可复现）。
    """
    results: list[dict[str, object]] = []
    eight = figure_eight()
    base_pos = np.asarray(eight["positions"])
    base_vel = np.asarray(eight["velocities"])

    for k in range(n_trials):
        off = seed_base * 0.02 * ((k % 7) - 3)
        pos = (base_pos + off).tolist()
        out = integrate(eight["masses"], pos, base_vel.tolist(), steps, dt, "verlet", max(1, steps // 200))  # type: ignore[arg-type]
        traj = np.asarray(out["trajectories"])
        # 回归度：末帧与首帧的总距离
        ret = float(np.sum(np.abs(traj[:, -1] - traj[:, 0])))
        if out["energy_drift"] < 0.05:  # type: ignore[operator]
            results.append({
                "offset": off,
                "return_distance": ret,
                "energy_drift": out["energy_drift"],
            })
    results.sort(key=lambda r: r["return_distance"])  # type: ignore[arg-type,return-value]
    return results[:5]
