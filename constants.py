import numpy as np

MU_EARTH = 3.986004418e14
R_EARTH = 6378137.0
OMEGA_EARTH = 7.2921158553e-5

SAMPLE_SATELLITES = [
    {
        "name": "Sat-01",
        "semi_major_axis": 6928000.0,
        "eccentricity": 0.001,
        "inclination": np.deg2rad(97.5),
        "raan": np.deg2rad(45.0),
        "arg_perigee": np.deg2rad(90.0),
        "epoch": 0.0,
        "priority": 10,
        "min_observation_duration": 60.0
    },
    {
        "name": "Sat-02",
        "semi_major_axis": 6928000.0,
        "eccentricity": 0.001,
        "inclination": np.deg2rad(53.0),
        "raan": np.deg2rad(120.0),
        "arg_perigee": np.deg2rad(0.0),
        "epoch": 100.0,
        "priority": 8,
        "min_observation_duration": 45.0
    },
    {
        "name": "Sat-03",
        "semi_major_axis": 7200000.0,
        "eccentricity": 0.002,
        "inclination": np.deg2rad(28.5),
        "raan": np.deg2rad(200.0),
        "arg_perigee": np.deg2rad(45.0),
        "epoch": 200.0,
        "priority": 6,
        "min_observation_duration": 30.0
    },
    {
        "name": "Sat-04",
        "semi_major_axis": 6800000.0,
        "eccentricity": 0.003,
        "inclination": np.deg2rad(82.0),
        "raan": np.deg2rad(300.0),
        "arg_perigee": np.deg2rad(180.0),
        "epoch": 150.0,
        "priority": 5,
        "min_observation_duration": 50.0
    }
]

SAMPLE_GROUND_STATIONS = [
    {
        "name": "Beijing",
        "latitude": np.deg2rad(39.9042),
        "longitude": np.deg2rad(116.4074),
        "altitude": 50.0,
        "min_elevation": np.deg2rad(10.0),
        "slew_time_per_degree": 0.5
    },
    {
        "name": "Sanya",
        "latitude": np.deg2rad(18.2528),
        "longitude": np.deg2rad(109.5119),
        "altitude": 10.0,
        "min_elevation": np.deg2rad(15.0),
        "slew_time_per_degree": 0.5
    },
    {
        "name": "Kashi",
        "latitude": np.deg2rad(39.4704),
        "longitude": np.deg2rad(75.9898),
        "altitude": 1300.0,
        "min_elevation": np.deg2rad(8.0),
        "slew_time_per_degree": 0.5
    }
]
