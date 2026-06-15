import numpy as np
from orbit import get_az_el_for_pass


def find_visibility_windows(satellite, ground_station, start_time, end_time, time_step=1.0):
    times = np.arange(start_time, end_time, time_step)
    az_list, el_list, range_list = get_az_el_for_pass(satellite, ground_station, times)

    min_elev = ground_station['min_elevation']
    above_horizon = el_list >= min_elev

    windows = []
    in_window = False
    window_start_idx = 0

    for idx, is_above in enumerate(above_horizon):
        if is_above and not in_window:
            in_window = True
            window_start_idx = idx
        elif not is_above and in_window:
            in_window = False
            window_end_idx = idx - 1

            window_times = times[window_start_idx:window_end_idx + 1]
            window_az = az_list[window_start_idx:window_end_idx + 1]
            window_el = el_list[window_start_idx:window_end_idx + 1]
            window_range = range_list[window_start_idx:window_end_idx + 1]

            max_el_idx = np.argmax(window_el)

            window = {
                'satellite_name': satellite['name'],
                'ground_station_name': ground_station['name'],
                'start_time': window_times[0],
                'end_time': window_times[-1],
                'duration': window_times[-1] - window_times[0],
                'max_elevation': window_el[max_el_idx],
                'max_elevation_time': window_times[max_el_idx],
                'az_at_max_el': window_az[max_el_idx],
                'range_at_max_el': window_range[max_el_idx],
                'start_az': window_az[0],
                'end_az': window_az[-1],
                'priority': satellite['priority'],
                'min_observation_duration': satellite['min_observation_duration'],
                'time_series': {
                    'times': window_times,
                    'az': window_az,
                    'el': window_el,
                    'range': window_range
                }
            }
            windows.append(window)

    if in_window:
        window_end_idx = len(times) - 1
        window_times = times[window_start_idx:window_end_idx + 1]
        window_az = az_list[window_start_idx:window_end_idx + 1]
        window_el = el_list[window_start_idx:window_end_idx + 1]
        window_range = range_list[window_start_idx:window_end_idx + 1]

        max_el_idx = np.argmax(window_el)

        window = {
            'satellite_name': satellite['name'],
            'ground_station_name': ground_station['name'],
            'start_time': window_times[0],
            'end_time': window_times[-1],
            'duration': window_times[-1] - window_times[0],
            'max_elevation': window_el[max_el_idx],
            'max_elevation_time': window_times[max_el_idx],
            'az_at_max_el': window_az[max_el_idx],
            'range_at_max_el': window_range[max_el_idx],
            'start_az': window_az[0],
            'end_az': window_az[-1],
            'priority': satellite['priority'],
            'min_observation_duration': satellite['min_observation_duration'],
            'time_series': {
                'times': window_times,
                'az': window_az,
                'el': window_el,
                'range': window_range
            }
        }
        windows.append(window)

    return windows


def compute_all_windows(satellites, ground_stations, start_time, end_time, time_step=1.0):
    all_windows = []
    for sat in satellites:
        for gs in ground_stations:
            windows = find_visibility_windows(sat, gs, start_time, end_time, time_step)
            all_windows.extend(windows)
    return all_windows


def group_windows_by_station(windows):
    grouped = {}
    for w in windows:
        gs_name = w['ground_station_name']
        if gs_name not in grouped:
            grouped[gs_name] = []
        grouped[gs_name].append(w)
    return grouped
