import numpy as np
from constants import MU_EARTH, R_EARTH, OMEGA_EARTH


def mean_to_eccentric(M, e, tol=1e-12, max_iter=100):
    if e < 0.8:
        E = M
    else:
        E = np.pi
    for _ in range(max_iter):
        dE = (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
        E -= dE
        if abs(dE) < tol:
            break
    return E


def true_to_eccentric(nu, e):
    cos_nu = np.cos(nu)
    sin_nu = np.sin(nu)
    E = np.arctan2(np.sqrt(1 - e**2) * sin_nu, e + cos_nu)
    return E


def mean_to_true(M, e):
    E = mean_to_eccentric(M, e)
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2),
                        np.sqrt(1 - e) * np.cos(E / 2))
    return nu


def propagate_kepler(a, e, i, raan, argp, epoch, t):
    n = np.sqrt(MU_EARTH / (a**3))
    dt = t - epoch
    M = n * dt
    M = M % (2 * np.pi)
    nu = mean_to_true(M, e)
    r = a * (1 - e * np.cos(mean_to_eccentric(M, e)))
    r_orb = np.array([
        r * np.cos(nu),
        r * np.sin(nu),
        0.0
    ])
    cos_raan = np.cos(raan)
    sin_raan = np.sin(raan)
    cos_i = np.cos(i)
    sin_i = np.sin(i)
    cos_argp = np.cos(argp)
    sin_argp = np.sin(argp)

    R3_raan = np.array([
        [cos_raan, -sin_raan, 0],
        [sin_raan, cos_raan, 0],
        [0, 0, 1]
    ])
    R1_i = np.array([
        [1, 0, 0],
        [0, cos_i, -sin_i],
        [0, sin_i, cos_i]
    ])
    R3_argp = np.array([
        [cos_argp, -sin_argp, 0],
        [sin_argp, cos_argp, 0],
        [0, 0, 1]
    ])
    R = R3_raan @ R1_i @ R3_argp
    r_eci = R @ r_orb
    return r_eci


def eci_to_ecef(r_eci, t):
    theta = OMEGA_EARTH * t
    cos_theta = np.cos(theta)
    sin_theta = np.sin(theta)
    R = np.array([
        [cos_theta, sin_theta, 0],
        [-sin_theta, cos_theta, 0],
        [0, 0, 1]
    ])
    return R @ r_eci


def get_ground_station_ecef(lat, lon, alt):
    N = R_EARTH / np.sqrt(1 - 0.00669437999013 * np.sin(lat)**2)
    x = (N + alt) * np.cos(lat) * np.cos(lon)
    y = (N + alt) * np.cos(lat) * np.sin(lon)
    z = (N * (1 - 0.00669437999013) + alt) * np.sin(lat)
    return np.array([x, y, z])


def ecef_to_enu(r_ecef, gs_ecef, lat, lon):
    delta = r_ecef - gs_ecef
    cos_lat = np.cos(lat)
    sin_lat = np.sin(lat)
    cos_lon = np.cos(lon)
    sin_lon = np.sin(lon)

    R = np.array([
        [-sin_lon, cos_lon, 0],
        [-sin_lat * cos_lon, -sin_lat * sin_lon, cos_lat],
        [cos_lat * cos_lon, cos_lat * sin_lon, sin_lat]
    ])
    r_enu = R @ delta
    return r_enu


def enu_to_az_el(r_enu):
    east, north, up = r_enu
    az = np.arctan2(east, north)
    if az < 0:
        az += 2 * np.pi
    rng = np.sqrt(east**2 + north**2 + up**2)
    el = np.arcsin(up / rng)
    return az, el, rng


def get_az_el_for_pass(sat, gs, times):
    r_eci_list = np.array([propagate_kepler(
        sat['semi_major_axis'],
        sat['eccentricity'],
        sat['inclination'],
        sat['raan'],
        sat['arg_perigee'],
        sat['epoch'],
        t
    ) for t in times])

    r_ecef_list = np.array([eci_to_ecef(r_eci, t) for r_eci, t in zip(r_eci_list, times)])

    gs_ecef = get_ground_station_ecef(gs['latitude'], gs['longitude'], gs['altitude'])

    az_list = []
    el_list = []
    range_list = []

    for r_ecef in r_ecef_list:
        r_enu = ecef_to_enu(r_ecef, gs_ecef, gs['latitude'], gs['longitude'])
        az, el, rng = enu_to_az_el(r_enu)
        az_list.append(az)
        el_list.append(el)
        range_list.append(rng)

    return np.array(az_list), np.array(el_list), np.array(range_list)
